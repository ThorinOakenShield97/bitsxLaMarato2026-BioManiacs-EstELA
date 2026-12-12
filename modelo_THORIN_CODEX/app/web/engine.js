/**
 * Port local de las reglas de modelo_FINAL/web/src/engine.
 * Mantener la especificación y el artefacto web del equipo como fuente de verdad.
 */
const DAY_MS = 86_400_000;
const number = (value) => value === '' || value === null || value === undefined
  || !Number.isFinite(Number(value)) ? null : Number(value);
const mean = (values) => {
  const valid = values.filter((value) => value !== null && value !== undefined);
  return valid.length ? valid.reduce((sum, value) => sum + value, 0) / valid.length : null;
};
const completeSum = (values) => values.some((value) => value === null || value === undefined)
  ? null : values.reduce((sum, value) => sum + value, 0);
const byDay = (records) => {
  const days = new Map();
  records.forEach((record) => days.set(record.day, [...(days.get(record.day) ?? []), record]));
  return [...days.entries()].sort(([a], [b]) => a - b);
};

function parseRecords(formValues) {
  if (!Array.isArray(formValues?.visits) || !formValues.visits.length) {
    throw new Error('Añade al menos un registro con fecha.');
  }
  return formValues.visits.map((visit) => {
    const day = Date.parse(`${visit.date}T12:00:00Z`) / DAY_MS;
    if (!visit.date || !Number.isFinite(day)) throw new Error('Añade una fecha válida a cada registro.');
    const q3 = number(visit.q3);
    const r3 = number(visit.r3);
    return {
      ...visit,
      day,
      total: number(visit.total),
      bulbar: number(visit.bulbar),
      respiratory: number(visit.respiratory),
      vc: number(visit.vc),
      weight: number(visit.weight),
      q3,
      q12: r3,
      gastrostomia: visit.q5b === true,
      vni: visit.vni === true,
      autoinforme: visit.autoinforme === true,
    };
  }).sort((a, b) => a.day - b.day);
}

function aggregate(model, records) {
  const p = model.parametros;
  const clinical = records.filter((r) => r.total !== null || r.bulbar !== null
    || r.respiratory !== null || r.q3 !== null || r.q12 !== null);
  return byDay(clinical).map(([day, group]) => {
    const evtGastro = group.some((r) => (r.q3 !== null && r.q3 <= p.aplicabilidad.gastrostomia_q3_max)
      || (p.aplicabilidad.gastrostomia_si_casilla && r.gastrostomia));
    const evtVni = group.some((r) => (r.q12 !== null && r.q12 <= p.aplicabilidad.vni_r3_max)
      || (p.aplicabilidad.vni_si_casilla && r.vni));
    const givenTotal = mean(group.map((r) => r.total));
    const total = givenTotal !== null && givenTotal >= p.alsfrs.total_min
      && givenTotal <= p.alsfrs.total_max ? givenTotal : null;
    return {
      day, total,
      bulbar: mean(group.map((r) => r.bulbar)),
      respiratory: mean(group.map((r) => r.respiratory)),
      evtGastro, evtVni,
      autoinforme: group.some((r) => r.autoinforme),
    };
  });
}

function capacitySeries(model, records) {
  const p = model.parametros.capacidad_vital;
  const byType = { FVC: [], SVC: [] };
  const daily = [];
  for (const [day, group] of byDay(records)) {
    let preferred = null;
    for (const type of p.preferencia_tipo) {
      const values = group.filter((r) => r.vcType === type).map((r) => r.vc)
        .filter((value) => value !== null && value >= p.intento_min_pct && value <= p.intento_max_pct);
      if (!values.length) continue;
      const point = { day, value: Math.max(...values) };
      byType[type].push(point);
      preferred ??= point;
    }
    if (preferred) daily.push(preferred);
  }
  return { byType, daily };
}

function weightSeries(model, records) {
  const p = model.parametros.peso;
  const weights = records.filter((r) => r.weight !== null && r.weight > p.minimo_exclusivo)
    .map((r) => {
      const key = String(r.weightUnit ?? '').trim().toLowerCase();
      return { day: r.day, weight: r.weight, unit: p.unidades[key] ?? null };
    });
  const counts = { kg: 0, lb: 0 };
  weights.forEach((w) => { if (w.unit) counts[w.unit] += 1; });
  const fallback = counts.kg === counts.lb
    ? (counts.kg ? p.desempate_unidad : p.unidad_si_ninguna)
    : (counts.kg > counts.lb ? 'kg' : 'lb');
  const accepted = [];
  const rejected = [];
  for (const [day, group] of byDay(weights)) {
    const value = mean(group.map((w) => w.weight * p.factor_a_kg[w.unit ?? fallback]));
    const previous = accepted.at(-1);
    if (previous && Math.abs(value / previous.value - 1) > p.salto_max_relativo) rejected.push(day);
    else accepted.push({ day, value });
  }
  return { accepted, rejected };
}

function latest(series, day, window) {
  for (let i = series.length - 1; i >= 0; i -= 1) {
    if (series[i].day <= day) return day - series[i].day <= window ? series[i].value : null;
  }
  return null;
}

function slope(model, series, day) {
  const p = model.parametros;
  const rules = p.pendientes;
  const points = series.filter((point) => point.day >= day - rules.ventana_dias && point.day <= day);
  if (points.length < rules.minimo_medidas
    || points.at(-1).day - points[0].day < rules.minimo_dias_entre_extremos) return null;
  const xs = points.map((point) => point.day / p.tiempo.dias_por_mes);
  const ys = points.map((point) => point.value);
  const mx = mean(xs); const my = mean(ys);
  const numerator = xs.reduce((sum, x, i) => sum + (x - mx) * (ys[i] - my), 0);
  const denominator = xs.reduce((sum, x) => sum + (x - mx) ** 2, 0);
  return denominator ? numerator / denominator : null;
}

export function deriveVisitInputs(formValues, model) {
  const rawRecords = parseRecords(formValues);
  const p = model.parametros;
  const firstClinicalDay = aggregate(model, rawRecords)[0]?.day;
  if (firstClinicalDay === undefined) throw new Error('Añade ALSFRS-R total o subescalas en al menos una fecha.');
  // El motor de referencia define el primer día ALSFRS-R como t0 = 0.
  const records = rawRecords.map((record) => ({ ...record, day: record.day - firstClinicalDay }));
  const days = aggregate(model, records);
  const capacities = capacitySeries(model, records);
  const weights = weightSeries(model, records);
  const bulbarPoints = days.flatMap((v) => v.bulbar === null ? [] : [{ day: v.day, value: v.bulbar }]);
  const onsetMonths = number(formValues.onsetMonths);
  const onsetDay = onsetMonths === null ? null : -onsetMonths * p.tiempo.dias_por_mes;
  const onsetPlausible = onsetDay !== null && onsetDay >= p.inicio_sintomas.dia_inicio_min
    && onsetDay <= p.inicio_sintomas.dia_inicio_max;
  let previousEvent = false;
  const assessments = days.map((visit, index) => {
    const applies = !visit.evtGastro && !visit.evtVni && !previousEvent;
    const eventReason = visit.evtGastro ? 'gastrostomia' : visit.evtVni ? 'vni' : 'evento_en_visita_anterior';
    previousEvent ||= !applies;
    const months = onsetPlausible ? (visit.day - onsetDay) / p.tiempo.dias_por_mes : null;
    const vcPoint = p.capacidad_vital.preferencia_tipo.map((type) => ({
      type, value: latest(capacities.byType[type], visit.day, p.capacidad_vital.ventana_dias),
    })).find((point) => point.value !== null);
    const weight = latest(weights.accepted, visit.day, p.peso.ventana_dias);
    const values = {
      bulbar: visit.bulbar,
      respiratoria: visit.respiratory,
      vc: vcPoint?.value ?? null,
      vc_tipo: vcPoint?.type ?? null,
      peso_pct_cambio: weight === null || !weights.accepted.length ? null
        : (weight / weights.accepted[0].value - 1) * p.peso.factor_porcentaje,
      dfs: months !== null && months > p.dfs.meses_min_exclusivo && visit.total !== null
        ? (p.dfs.puntuacion_max - visit.total) / months : null,
      pend_bulbar: slope(model, bulbarPoints, visit.day),
      pend_vc: slope(model, capacities.daily, visit.day),
      edad: number(formValues.age),
      meses_desde_inicio: months,
      sexo_mujer: formValues.sex === '' ? null : Number(formValues.sex === 'woman'),
      inicio_bulbar: formValues.onset === 'limb' ? 'limb' : formValues.onset === 'bulbar' ? 'bulbar' : 'unknown',
    };
    const warnings = [];
    if (!applies) warnings.push({ codigo: 'no_aplica', detalle: eventReason });
    if (visit.autoinforme) warnings.push({ codigo: 'autoinforme' });
    if (onsetDay !== null && !onsetPlausible) warnings.push({ codigo: 'inicio_no_plausible' });
    if (values.dfs === null) warnings.push({ codigo: 'sin_dfs' });
    if (!vcPoint && capacities.daily.some((point) => point.day <= visit.day)) warnings.push({ codigo: 'dato_antiguo', variable: 'vc' });
    if (weight === null && weights.accepted.some((point) => point.day <= visit.day)) warnings.push({ codigo: 'dato_antiguo', variable: 'peso' });
    if (weights.rejected.some((day) => day <= visit.day)) warnings.push({ codigo: 'peso_salto_descartado' });
    for (const variable of ['pend_bulbar', 'pend_vc']) {
      if (values[variable] === null) warnings.push({ codigo: 'pendiente_no_calculable', variable });
    }
    if (applies) {
      for (const variable of model.variables.filter((item) => item.tipo === 'continua')) {
        const value = values[variable.nombre];
        if (value !== null && (value < variable.p1 || value > variable.p99)) {
          warnings.push({ codigo: 'fuera_rango', variable: variable.nombre, valor: value, p1: variable.p1, p99: variable.p99 });
        }
      }
    }
    return { day: visit.day, date: new Date((visit.day + firstClinicalDay) * DAY_MS).toISOString().slice(0, 10), index,
      visit, values, applies, warnings, eventReason };
  });
  const current = assessments.at(-1);
  return {
    values: current.values,
    current: current.visit,
    eventVisit: assessments.find((assessment) => !assessment.applies),
    r3Missing: current.visit.respiratory === null,
    assessments,
    derived: {
      visitMonth: (current.day - days[0].day) / p.tiempo.dias_por_mes,
      onsetMonthsAtVisit: current.values.meses_desde_inicio,
      weightPctChange: current.values.peso_pct_cambio,
      dfs: current.values.dfs,
      bulbarSlope: current.values.pend_bulbar,
      vitalCapacitySlope: current.values.pend_vc,
      vitalCapacity: current.values.vc,
      vitalCapacityType: current.values.vc_tipo,
      current: { ...current.visit, date: current.date },
      visits: assessments,
      warnings: current.warnings,
      applies: current.applies,
    },
    visits: assessments,
  };
}

function featureValues(model, values, month) {
  const features = {};
  for (const variable of model.variables) {
    const name = variable.nombre;
    if (variable.tipo === 'intercepto') features[name] = variable.valor;
    else if (variable.tipo === 'indicador') features[name] = Number(values[variable.de] === null);
    else if (variable.tipo === 'continua') features[name] = values[name] ?? variable.mediana_imputacion;
    else if (name === 'sexo_mujer') features[name] = values.sexo_mujer ?? 0;
    else if (name === 'vc_SVC') features[name] = Number(values.vc_tipo === 'SVC');
    else if (name === 'inicio_bulbar') features[name] = Number(values.inicio_bulbar === 'bulbar');
    else if (name === 'inicio_desconocido') features[name] = Number(values.inicio_bulbar === 'unknown');
    else if (variable.tipo === 'horizonte') features[name] = name === 's2' ? month * month : month;
  }
  const allowedMissing = new Set(model.indicadores_ausente);
  Object.keys(features).filter((name) => name.endsWith('_ausente') && !allowedMissing.has(name))
    .forEach((name) => delete features[name]);
  return features;
}

export function predictCif(model, values) {
  let survival = 1;
  const cif = Object.fromEntries(model.categorias.filter((category) => category !== 'sin_evento')
    .map((category) => [category, 0]));
  const result = {};
  for (const month of model.horizonte.valores_s) {
    const features = featureValues(model, values, month);
    const logits = model.categorias.filter((category) => category !== 'sin_evento').map((category) =>
      Object.entries(features).reduce((sum, [name, value]) => sum + (model.coeficientes[category]?.[name] ?? 0) * value, 0));
    const maxLogit = Math.max(0, ...logits);
    const expLogits = logits.map((value) => Math.exp(value - maxLogit));
    const expReference = Math.exp(-maxLogit);
    const denominator = expReference + expLogits.reduce((sum, value) => sum + value, 0);
    const pReference = expReference / denominator;
    const probs = expLogits.map((value) => value / denominator);
    model.categorias.filter((category) => category !== 'sin_evento').forEach((category, i) => {
      cif[category] += survival * probs[i];
    });
    survival *= pReference;
    if (model.salidas.cif_horizontes_mostrados.includes(month)) {
      result[month] = {
        solo_gastrostomia: cif.solo_gastrostomia,
        solo_vni: cif.solo_vni,
        ambos: cif.ambos,
        muerte: cif.muerte,
        respiracion_antes_o_a_la_vez: cif.solo_vni + cif.ambos,
        sin_evento: survival,
      };
    }
  }
  return result;
}

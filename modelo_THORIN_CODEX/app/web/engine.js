/**
 * Predictor web for the team-final model. Port of the feature design and CIF
 * recurrence used by modelo_FINAL/app/motor.py. This prototype still needs a
 * numerical parity review against reference outputs before clinical/demo use.
 */
export const CATEGORIES = [
  'sin_evento', 'solo_gastrostomia', 'solo_vni', 'ambos', 'muerte',
];

const DAY_MS = 24 * 60 * 60 * 1000;
const asNumber = (value) => (value === '' || value === null || value === undefined
  || !Number.isFinite(Number(value)) ? null : Number(value));

function dayAt(date) {
  return Date.parse(`${date}T12:00:00Z`) / DAY_MS;
}

function latestMeasure(visits, key, date, lookbackDays) {
  const lower = date - lookbackDays;
  const candidates = visits.filter((visit) => visit.day >= lower && visit.day <= date
    && visit[key] !== null).sort((a, b) => b.day - a.day);
  return candidates[0] ?? null;
}

function slope(visits, key, date, daysPerMonth) {
  const points = visits.filter((visit) => visit.day >= date - 6 * daysPerMonth
    && visit.day <= date && visit[key] !== null).sort((a, b) => a.day - b.day);
  if (points.length < 2 || points.at(-1).day - points[0].day < 30) return null;
  const xs = points.map((point) => point.day / daysPerMonth);
  const ys = points.map((point) => point[key]);
  const meanX = xs.reduce((sum, item) => sum + item, 0) / xs.length;
  const meanY = ys.reduce((sum, item) => sum + item, 0) / ys.length;
  const numerator = xs.reduce((sum, x, index) => sum + (x - meanX) * (ys[index] - meanY), 0);
  const denominator = xs.reduce((sum, x) => sum + (x - meanX) ** 2, 0);
  return denominator ? numerator / denominator : null;
}

export function deriveVisitInputs(formValues, model) {
  if (!Array.isArray(formValues?.visits) || formValues.visits.length === 0
      || formValues.visits.some((visit) => !visit || typeof visit.date !== 'string' || !visit.date)) {
    throw new Error('Añade al menos una visita completa con fecha.');
  }
  const parsed = formValues.visits.map((visit) => ({
    ...visit,
    day: dayAt(visit.date),
    bulbar: asNumber(visit.bulbar),
    respiratory: asNumber(visit.respiratory),
    total: asNumber(visit.total),
    vc: asNumber(visit.vc),
    weight: asNumber(visit.weight),
    q3: asNumber(visit.q3),
    r3: asNumber(visit.r3),
  })).sort((a, b) => a.day - b.day);

  const current = parsed.at(-1);
  if (!current) throw new Error('Añade al menos una visita con fecha.');
  const daysPerMonth = model.dias_por_mes ?? 30.44;
  const firstDay = parsed[0].day;
  const monthFromFirst = (current.day - firstDay) / daysPerMonth;
  const monthsSinceOnset = asNumber(formValues.onsetMonths);
  const onsetAtCurrent = monthsSinceOnset === null ? null : monthsSinceOnset + monthFromFirst;

  const vcMeasure = latestMeasure(parsed, 'vc', current.day, 90);
  const weightMeasure = latestMeasure(parsed, 'weight', current.day, 60);
  const firstWeight = parsed.find((visit) => visit.weight !== null)?.weight ?? null;
  const pesoPct = (weightMeasure && firstWeight !== null && firstWeight !== 0)
    ? (weightMeasure.weight / firstWeight - 1) * 100 : null;
  const dfs = (current.total !== null && onsetAtCurrent !== null && onsetAtCurrent > 0)
    ? (48 - current.total) / onsetAtCurrent : null;

  const values = {
    bulbar: current.bulbar,
    respiratoria: current.respiratory,
    vc: vcMeasure?.vc ?? null,
    vc_tipo: vcMeasure?.vcType ?? null,
    peso_pct_cambio: pesoPct,
    dfs,
    pend_bulbar: slope(parsed, 'bulbar', current.day, daysPerMonth),
    pend_vc: slope(parsed, 'vc', current.day, daysPerMonth),
    edad: asNumber(formValues.age),
    meses_desde_inicio: onsetAtCurrent,
    sexo_mujer: formValues.sex === '' ? null : Number(formValues.sex === 'woman'),
    inicio_bulbar: formValues.onset || 'unknown',
  };

  const eventVisit = parsed.find((visit) => visit.q3 !== null && visit.q3 <= 1
    || visit.q5b === true || visit.r3 !== null && visit.r3 <= 3);
  const r3Missing = current.r3 === null;
  return {
    values,
    current,
    eventVisit,
    r3Missing,
    derived: {
      visitMonth: monthFromFirst,
      onsetMonthsAtVisit: onsetAtCurrent,
      weightPctChange: pesoPct,
      dfs,
      bulbarSlope: values.pend_bulbar,
      vitalCapacitySlope: values.pend_vc,
      vitalCapacity: values.vc,
      vitalCapacityType: values.vc_tipo,
    },
    visits: parsed,
  };
}

function makeFeatures(model, values, month) {
  const medians = model.medianas_imputacion;
  const features = {
    const: 1,
    vc_ausente: Number(values.vc === null),
    peso_pct_cambio_ausente: Number(values.peso_pct_cambio === null),
    dfs_ausente: Number(values.dfs === null),
    pend_bulbar_ausente: Number(values.pend_bulbar === null),
    pend_vc_ausente: Number(values.pend_vc === null),
    edad_ausente: Number(values.edad === null),
    bulbar: values.bulbar ?? medians.bulbar,
    respiratoria: values.respiratoria ?? medians.respiratoria,
    vc: values.vc ?? medians.vc,
    peso_pct_cambio: values.peso_pct_cambio ?? medians.peso_pct_cambio,
    dfs: values.dfs ?? medians.dfs,
    pend_bulbar: values.pend_bulbar ?? medians.pend_bulbar,
    pend_vc: values.pend_vc ?? medians.pend_vc,
    edad: values.edad ?? medians.edad,
    meses_desde_inicio: values.meses_desde_inicio ?? medians.meses_desde_inicio,
    sexo_mujer: values.sexo_mujer ?? model.moda_sexo_mujer ?? 0,
    vc_SVC: Number(values.vc_tipo === 'SVC'),
    inicio_bulbar: Number(values.inicio_bulbar === 'bulbar'),
    inicio_desconocido: Number(values.inicio_bulbar === 'unknown'),
    s: month,
    s2: month * month,
  };
  const allowedMissing = new Set(model.indicadores_ausente ?? []);
  for (const name of Object.keys(features)) {
    if (name.endsWith('_ausente') && !allowedMissing.has(name)) delete features[name];
  }
  return features;
}

export function predictCif(model, values) {
  let survival = 1;
  const cif = [0, 0, 0, 0, 0];
  const byHorizon = {};
  const coefficients = model.coeficientes;
  const explicitReference = Object.hasOwn(coefficients, 'sin_evento');

  for (let month = 1; month <= model.horizonte_max_meses; month += 1) {
    const features = makeFeatures(model, values, month);
    const logits = CATEGORIES.map((category) => {
      const beta = coefficients[category];
      if (!beta && category === 'sin_evento' && !explicitReference) return 0;
      if (!beta) return 0;
      return Object.entries(features).reduce((sum, [name, value]) => (
        sum + Number(beta[name] ?? 0) * value
      ), 0);
    });
    const maxLogit = Math.max(...logits);
    const expLogits = logits.map((logit) => Math.exp(logit - maxLogit));
    const total = expLogits.reduce((sum, value) => sum + value, 0);
    const probabilities = expLogits.map((value) => value / total);
    for (let category = 1; category < CATEGORIES.length; category += 1) {
      cif[category] += survival * probabilities[category];
    }
    survival *= probabilities[0];

    if ([3, 6, 12].includes(month)) {
      byHorizon[month] = {
        solo_gastrostomia: cif[1],
        solo_vni: cif[2],
        ambos: cif[3],
        muerte: cif[4],
        respiracion_antes_o_a_la_vez: cif[2] + cif[3],
        sin_evento: survival,
      };
    }
  }
  return byHorizon;
}

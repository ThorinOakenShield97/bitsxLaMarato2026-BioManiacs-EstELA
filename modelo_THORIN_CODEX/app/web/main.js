import { deriveVisitInputs, predictCif } from './engine.js';

const MODEL_URL = '../../results/modelo_web.json';
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const words = {
  es: {
    prototype: 'Prototipo de investigación · no usar para decisiones clínicas', local: 'Cálculo en este dispositivo', language: 'Idioma',
    eyebrow: 'Una herramienta para conversar', title: 'Respiración y nutrición, en la misma visita.', lead: 'Revisad juntos cómo podrían evolucionar algunos eventos en los próximos meses. La estimación acompaña la conversación; no decide tratamientos.', scope: 'El modelo se entrenó con PRO-ACT. Predice tratamientos registrados en esa cohorte, no cuándo son clínicamente necesarios.',
    stepPrepare: 'Preparar visita', stepShared: 'Verlo juntos', stepClinical: 'Detalle profesional', clinicianStep: 'Paso 1 · profesional', prepareTitle: 'Datos de la visita', prepareHint: 'Introduce datos disponibles en la historia clínica. No hace falta escribir el nombre de la persona.', contextTitle: 'Contexto clínico', age: 'Edad en la visita actual', years: 'años', sex: 'Sexo', notRecorded: 'No consta', woman: 'Mujer', man: 'Hombre', onset: 'Inicio de síntomas', unknown: 'Desconocido', limb: 'Extremidades', bulbarOnset: 'Bulbar', duration: 'Meses desde el inicio hasta la primera visita', months: 'meses', measurements: 'Mediciones', visitHistory: 'Visitas disponibles', addVisit: 'Añadir visita', visitHint: 'Añade las visitas anteriores si están disponibles. El portal calcula la evolución a partir de sus fechas; los valores derivados se podrán revisar antes del resultado.', privacy: 'Los datos viven solo en esta pestaña. No se guardan en una cuenta ni se envían a un servidor.', calculate: 'Calcular estimación',
    sharedStep: 'Vista compartida', sharedTitle: 'Una estimación para revisar juntos', editVisit: 'Revisar datos', mainQuestion: 'RESPIRACIÓN ANTES O A LA VEZ QUE NUTRICIÓN', inNext: 'Estimación en los próximos', estimated: 'estimación del modelo', resultMeaning: 'Probabilidad estimada de que se registre VNI antes o en el mismo intervalo que gastrostomía.', scenarios: 'Posibles escenarios', scenariosTitle: 'Qué representa cada estimación', showDeath: 'Mostrar el desglose de mortalidad', deathHidden: 'La mortalidad forma parte del cálculo. Su cifra no se muestra en esta vista; por eso los resultados visibles no suman toda la distribución.', howRead: 'Cómo leer estos resultados', howReadText: 'Son probabilidades estimadas por un modelo entrenado con datos de PRO-ACT. No son una certeza para una persona concreta.', whatItIsNot: 'Qué no significa', notNeed: 'El modelo refleja tratamientos registrados; no determina cuándo son necesarios ni recomienda iniciarlos.', talk: 'Para conversar', talkTitle: 'Preguntas que pueden ayudar en la visita', q1: '¿Qué cambios en respiración, deglución o peso queremos revisar?', q2: '¿Qué preferencias o preocupaciones quiere compartir la persona?', q3: '¿Cuándo tendría sentido volver a hablar de estas opciones?', print: 'Imprimir resumen', openClinical: 'Abrir detalle profesional', limit: 'La discriminación respiratoria interna es moderada y el modelo aún necesita validación externa. Interpreta el resultado junto con la valoración clínica.', clinicianDetail: 'Detalle profesional', clinicalTitle: 'Entradas y cálculo', backShared: 'Volver a la vista compartida', method: 'Método y límites', methodTitle: 'Modelo de riesgos competitivos', methodText: 'En cada mes, el modelo estima cinco categorías: seguir sin evento, gastrostomía primero, VNI primero, ambos en el mismo intervalo y muerte antes de esos tratamientos. Los riesgos acumulados se obtienen combinando las probabilidades mensuales.', methodLimit: 'Las etiquetas proceden de PRO-ACT y dependen de la forma en que los eventos se midieron y registraron en esa cohorte.', footer: 'Prototipo de investigación del modelo Codex · PRO-ACT', projectContext: 'Contexto metodológico',
    visit: 'Visita', date: 'Fecha de la visita', total: 'ALSFRS-R total', points: 'puntos / 48', bulbar: 'Subescala bulbar', respiratory: 'Subescala respiratoria', scale: 'puntos', vc: 'Capacidad vital', percent: '% previsto', vcType: 'Tipo de medición', fvc: 'FVC', svc: 'SVC', weight: 'Peso', kg: 'kg', q3: 'Q3 · deglución', q3Help: 'Criterio operativo de evento en PRO-ACT: ≤ 1.', q5b: 'Q5b · gastrostomía registrada', q5bUnknown: 'No consta', q5bNo: 'No', q5bYes: 'Sí', r3: 'R3 · insuficiencia respiratoria', r3Help: 'Criterio operativo de evento en PRO-ACT: ≤ 3.', noData: 'No consta', remove: 'Quitar visita', dateRequired: 'Añade una fecha para cada visita y comprueba que no haya fechas repetidas.', ageRange: 'Revisa la edad: debe estar entre 18 y 100 años.', durationRange: 'Indica los meses desde el inicio en la primera visita (mayor que 0).', needR3: 'No se puede calcular una estimación aplicable: falta R3 en la visita más reciente. El modelo se entrenó en visitas con R3 conocido y superior a 3.', eventAlready: 'Según los criterios operativos del desenlace en PRO-ACT, ya se había alcanzado un evento en una de las visitas introducidas. Esta predicción de primer evento no aplica después de ese punto.', needFunction: 'Completa las subescalas bulbar y respiratoria de la visita más reciente para mostrar una estimación.', modelLoadError: 'No se pudo cargar el archivo de coeficientes del modelo. Abre la aplicación desde el servidor local indicado en el README del portal.', calculationError: 'No se pudo calcular la estimación. Revisa los datos y vuelve a intentarlo.',
    months3: '3 meses', months6: '6 meses', months12: '12 meses', per100: 'Aproximadamente {n} de cada 100 según el modelo', gastroFirst: 'Gastrostomía primero', vniFirst: 'VNI primero', both: 'Ambos en el mismo intervalo', noEvent: 'Sin evento observado', death: 'Muerte antes de esos tratamientos', combined: 'Respiración antes o a la vez', applicability: 'Aplicabilidad', eligible: 'No se han detectado criterios de evento previos en las visitas introducidas; R3 está informado y > 3.', inputsUsed: 'Valores usados en el cálculo', derivedTitle: 'Variables derivadas de la trayectoria', observedVisits: 'Visitas introducidas', sexWoman: 'Mujer', sexMan: 'Hombre', onsetBulbar: 'Bulbar', onsetLimb: 'Extremidades', onsetUnknown: 'Desconocido', missing: 'Imputada con la mediana de entrenamiento', notAvailable: 'No disponible', visitDate: 'Fecha usada como visita índice', modelMethod: 'Ajuste', modelRef: 'Origen de parámetros', firstVisitMonth: 'Meses desde la primera visita', symptomDurationAtIndex: 'Meses desde inicio de síntomas en esta visita', weightChange: 'Cambio de peso respecto a primera medida', deltaFs: 'ΔFS calculado', bulbarSlope: 'Pendiente bulbar (6 meses)', vcSlope: 'Pendiente de capacidad vital (6 meses)', limitNotice: 'El portal está en desarrollo. Antes de usar estos resultados incluso en una demostración, hay que comprobar su coincidencia numérica con la aplicación de referencia.',
  },
  ca: {
    prototype: 'Prototip de recerca · no utilitzar per prendre decisions clíniques', local: 'Càlcul en aquest dispositiu', language: 'Idioma',
    eyebrow: 'Una eina per conversar', title: 'Respiració i nutrició, a la mateixa visita.', lead: 'Reviseu plegats com podrien evolucionar alguns esdeveniments els pròxims mesos. L’estimació acompanya la conversa; no decideix tractaments.', scope: 'El model s’ha entrenat amb PRO-ACT. Prediu tractaments registrats en aquella cohort, no quan són clínicament necessaris.',
    stepPrepare: 'Preparar visita', stepShared: 'Veure-ho plegats', stepClinical: 'Detall professional', clinicianStep: 'Pas 1 · professional', prepareTitle: 'Dades de la visita', prepareHint: 'Introdueix les dades disponibles a la història clínica. No cal escriure el nom de la persona.', contextTitle: 'Context clínic', age: 'Edat en la visita actual', years: 'anys', sex: 'Sexe', notRecorded: 'No consta', woman: 'Dona', man: 'Home', onset: 'Inici dels símptomes', unknown: 'Desconegut', limb: 'Extremitats', bulbarOnset: 'Bulbar', duration: 'Mesos des de l’inici fins a la primera visita', months: 'mesos', measurements: 'Mesures', visitHistory: 'Visites disponibles', addVisit: 'Afegir visita', visitHint: 'Afegeix les visites anteriors si estan disponibles. El portal calcula l’evolució a partir de les dates; els valors derivats es podran revisar abans del resultat.', privacy: 'Les dades només són en aquesta pestanya. No es guarden en un compte ni s’envien a cap servidor.', calculate: 'Calcular estimació',
    sharedStep: 'Vista compartida', sharedTitle: 'Una estimació per revisar plegats', editVisit: 'Revisar dades', mainQuestion: 'RESPIRACIÓ ABANS O ALHORA QUE NUTRICIÓ', inNext: 'Estimació en els pròxims', estimated: 'estimació del model', resultMeaning: 'Probabilitat estimada que es registri VNI abans o en el mateix interval que la gastrostomia.', scenarios: 'Possibles escenaris', scenariosTitle: 'Què representa cada estimació', showDeath: 'Mostrar el desglossament de mortalitat', deathHidden: 'La mortalitat forma part del càlcul. La seva xifra no es mostra en aquesta vista; per això els resultats visibles no sumen tota la distribució.', howRead: 'Com llegir aquests resultats', howReadText: 'Són probabilitats estimades per un model entrenat amb dades de PRO-ACT. No són una certesa per a una persona concreta.', whatItIsNot: 'Què no vol dir', notNeed: 'El model reflecteix tractaments registrats; no determina quan són necessaris ni recomana iniciar-los.', talk: 'Per conversar', talkTitle: 'Preguntes que poden ajudar durant la visita', q1: 'Quins canvis en la respiració, la deglució o el pes volem revisar?', q2: 'Quines preferències o preocupacions vol compartir la persona?', q3: 'Quan tindria sentit tornar a parlar d’aquestes opcions?', print: 'Imprimir resum', openClinical: 'Obrir el detall professional', limit: 'La discriminació respiratòria interna és moderada i el model encara necessita validació externa. Interpreta el resultat juntament amb la valoració clínica.', clinicianDetail: 'Detall professional', clinicalTitle: 'Entrades i càlcul', backShared: 'Tornar a la vista compartida', method: 'Mètode i límits', methodTitle: 'Model de riscos competitius', methodText: 'Cada mes, el model estima cinc categories: continuar sense esdeveniment, gastrostomia primer, VNI primer, totes dues en el mateix interval i mort abans d’aquests tractaments. Els riscos acumulats combinen les probabilitats mensuals.', methodLimit: 'Les etiquetes provenen de PRO-ACT i depenen de com es van mesurar i registrar els esdeveniments en aquella cohort.', footer: 'Prototip de recerca del model Codex · PRO-ACT', projectContext: 'Context metodològic',
    visit: 'Visita', date: 'Data de la visita', total: 'ALSFRS-R total', points: 'punts / 48', bulbar: 'Subescala bulbar', respiratory: 'Subescala respiratòria', scale: 'punts', vc: 'Capacitat vital', percent: '% predit', vcType: 'Tipus de mesura', fvc: 'FVC', svc: 'SVC', weight: 'Pes', kg: 'kg', q3: 'Q3 · deglució', q3Help: 'Criteri operatiu d’esdeveniment a PRO-ACT: ≤ 1.', q5b: 'Q5b · gastrostomia registrada', q5bUnknown: 'No consta', q5bNo: 'No', q5bYes: 'Sí', r3: 'R3 · insuficiència respiratòria', r3Help: 'Criteri operatiu d’esdeveniment a PRO-ACT: ≤ 3.', noData: 'No consta', remove: 'Treure visita', dateRequired: 'Afegeix una data a cada visita i comprova que no hi hagi dates repetides.', ageRange: 'Revisa l’edat: ha de ser entre 18 i 100 anys.', durationRange: 'Indica els mesos des de l’inici en la primera visita (més de 0).', needR3: 'No es pot calcular una estimació aplicable: falta R3 en la visita més recent. El model s’ha entrenat amb visites amb R3 conegut i superior a 3.', eventAlready: 'Segons els criteris operatius del desenllaç a PRO-ACT, ja s’havia assolit un esdeveniment en una de les visites introduïdes. Aquesta predicció del primer esdeveniment no s’aplica després d’aquest punt.', needFunction: 'Completa les subescales bulbar i respiratòria de la visita més recent per mostrar una estimació.', modelLoadError: 'No s’ha pogut carregar el fitxer de coeficients del model. Obre l’aplicació des del servidor local indicat al README del portal.', calculationError: 'No s’ha pogut calcular l’estimació. Revisa les dades i torna-ho a provar.',
    months3: '3 mesos', months6: '6 mesos', months12: '12 mesos', per100: 'Aproximadament {n} de cada 100 segons el model', gastroFirst: 'Gastrostomia primer', vniFirst: 'VNI primer', both: 'Tots dos en el mateix interval', noEvent: 'Sense esdeveniment observat', death: 'Mort abans d’aquests tractaments', combined: 'Respiració abans o alhora', applicability: 'Aplicabilitat', eligible: 'No s’han detectat criteris d’esdeveniment previs en les visites introduïdes; R3 consta i és > 3.', inputsUsed: 'Valors utilitzats en el càlcul', derivedTitle: 'Variables derivades de la trajectòria', observedVisits: 'Visites introduïdes', sexWoman: 'Dona', sexMan: 'Home', onsetBulbar: 'Bulbar', onsetLimb: 'Extremitats', onsetUnknown: 'Desconegut', missing: 'Imputada amb la mediana d’entrenament', notAvailable: 'No disponible', visitDate: 'Data utilitzada com a visita índex', modelMethod: 'Ajust', modelRef: 'Origen dels paràmetres', firstVisitMonth: 'Mesos des de la primera visita', symptomDurationAtIndex: 'Mesos des de l’inici dels símptomes en aquesta visita', weightChange: 'Canvi de pes respecte a la primera mesura', deltaFs: 'ΔFS calculat', bulbarSlope: 'Pendent bulbar (6 mesos)', vcSlope: 'Pendent de capacitat vital (6 mesos)', limitNotice: 'El portal està en desenvolupament. Abans d’utilitzar aquests resultats, fins i tot en una demostració, cal comprovar-ne la coincidència numèrica amb l’aplicació de referència.',
  },
};

Object.assign(words.es, {
  footer: 'Prototipo de investigación del modelo final del equipo · PRO-ACT',
  dateRequired: 'Añade una fecha válida a cada visita. No puede haber fechas repetidas ni posteriores a hoy.',
  durationRange: 'Si indicas la duración, debe ser mayor que cero.',
  vcHelp: 'En la visita, usa el mayor porcentaje previsto de los ensayos FVC; si no hay FVC, el valor SVC.',
  weightUnit: 'Unidad del peso',
  lb: 'lb',
  recordedTreatments: 'Tratamientos y origen del dato',
  vni: 'VNI ya registrada en esta fecha',
  autoinforme: 'Dato comunicado por la persona',
  durationOptional: 'Opcional; si no consta, el modelo aplica su imputación prevista y no se calcula ΔFS.',
  deathPreference: 'Deja esta opción desactivada si la persona prefiere no ver ese desglose; se puede hablar de esta preferencia antes de compartir el resultado.',
  missingDfs: 'No hay información suficiente para calcular ΔFS. El modelo utilizará la imputación prevista; interpreta con cautela los riesgos respiratorios.',
  missingInputs: 'Hay datos ausentes. El detalle profesional muestra qué valores se imputaron con las medianas de entrenamiento.',
  ageRange: 'Indica la edad (18–100 años) y selecciona sexo para este cálculo.',
  eligible: 'No se detectaron criterios operativos de gastrostomía o VNI en esta visita ni en las anteriores.',
  modelLoadError: 'No se pudo cargar el modelo local o su checksum no coincide. Abre la aplicación desde el servidor local indicado en el README.',
});
Object.assign(words.ca, {
  footer: 'Prototip de recerca del model final de l’equip · PRO-ACT',
  dateRequired: 'Afegeix una data vàlida a cada visita. No hi pot haver dates repetides ni posteriors a avui.',
  durationRange: 'Si indiques la durada, ha de ser superior a zero.',
  vcHelp: 'A la visita, utilitza el percentatge predit més alt dels assajos FVC; si no hi ha FVC, el valor SVC.',
  weightUnit: 'Unitat del pes',
  lb: 'lb',
  recordedTreatments: 'Tractaments i origen de la dada',
  vni: 'VNI ja registrada en aquesta data',
  autoinforme: 'Dada comunicada per la persona',
  durationOptional: 'Opcional; si no consta, el model aplica la imputació prevista i no es calcula ΔFS.',
  deathPreference: 'Deixa aquesta opció desactivada si la persona prefereix no veure aquest desglossament; es pot parlar d’aquesta preferència abans de compartir el resultat.',
  missingDfs: 'No hi ha prou informació per calcular ΔFS. El model utilitzarà la imputació prevista; interpreta amb cautela els riscos respiratoris.',
  missingInputs: 'Hi ha dades absents. El detall professional mostra quins valors s’han imputat amb les medianes d’entrenament.',
  ageRange: 'Indica l’edat (18–100 anys) i selecciona el sexe per a aquest càlcul.',
  eligible: 'No s’han detectat criteris operatius de gastrostomia o VNI en aquesta visita ni en les anteriors.',
  modelLoadError: 'No s’ha pogut carregar el model local o no coincideix el checksum. Obre l’aplicació des del servidor local indicat al README.',
});

let language = 'es';
let model = null;
let currentResult = null;
let visitCount = 0;

function t(key) { return words[language][key] ?? words.es[key] ?? key; }
function setLanguage(next) {
  language = next;
  document.documentElement.lang = next;
  $$('[data-i18n]').forEach((node) => { node.textContent = t(node.dataset.i18n); });
  $$('.visit-card').forEach(refreshVisitLabels);
  if (currentResult) renderResult(currentResult);
}

function numberField(id, key, min, max, step = 1, helpKey = null) {
  const help = helpKey ? `<small class="field-note">${t(helpKey)}</small>` : '';
  return `<label><span>${t(key)}</span><input data-field="${id}" type="number" min="${min}" max="${max}" step="${step}" inputmode="decimal" autocomplete="off" aria-label="${t(key)}">${help}</label>`;
}

function visitTemplate(index) {
  return `<article class="card visit-card" data-visit="${index}">
    <div class="visit-card-head"><h3 data-visit-title>${t('visit')} ${index + 1}</h3><button type="button" class="button text-button remove-visit" data-i18n="remove">${t('remove')}</button></div>
    <div class="visit-grid">
      <label><span data-i18n="date">${t('date')}</span><input data-field="date" type="date" required aria-label="${t('date')}"></label>
      ${numberField('total', 'total', 0, 48, 1)}
      ${numberField('bulbar', 'bulbar', 0, 12, 1)}
      ${numberField('respiratory', 'respiratory', 4, 12, 1)}
      ${numberField('vc', 'vc', 10, 200, 0.1, 'vcHelp')}
      <label><span data-i18n="vcType">${t('vcType')}</span><select data-field="vcType" aria-label="${t('vcType')}"><option value="FVC">${t('fvc')}</option><option value="SVC">${t('svc')}</option></select></label>
      ${numberField('weight', 'weight', 1, 500, 0.1)}
      <label><span data-i18n="weightUnit">${t('weightUnit')}</span><select data-field="weightUnit" aria-label="${t('weightUnit')}"><option value="kg">${t('kg')}</option><option value="lb">${t('lb')}</option></select></label>
      <label><span data-i18n="q3">${t('q3')}</span><select data-field="q3" aria-label="${t('q3')}"><option value="">${t('noData')}</option><option value="4">4</option><option value="3">3</option><option value="2">2</option><option value="1">1</option><option value="0">0</option></select><small class="field-note" data-i18n="q3Help">${t('q3Help')}</small></label>
      <label><span data-i18n="q5b">${t('q5b')}</span><select data-field="q5b" aria-label="${t('q5b')}"><option value="unknown">${t('q5bUnknown')}</option><option value="no">${t('q5bNo')}</option><option value="yes">${t('q5bYes')}</option></select></label>
      <label><span data-i18n="r3">${t('r3')}</span><select data-field="r3" aria-label="${t('r3')}"><option value="">${t('noData')}</option><option value="4">4</option><option value="3">3</option><option value="2">2</option><option value="1">1</option><option value="0">0</option></select><small class="field-note" data-i18n="r3Help">${t('r3Help')}</small></label>
      <fieldset class="visit-flags"><legend data-i18n="recordedTreatments">${t('recordedTreatments')}</legend><label class="toggle-line"><input data-field="vni" type="checkbox"><span data-i18n="vni">${t('vni')}</span></label><label class="toggle-line"><input data-field="autoinforme" type="checkbox"><span data-i18n="autoinforme">${t('autoinforme')}</span></label></fieldset>
    </div>
  </article>`;
}

function addVisit() {
  const wrapper = document.createElement('div');
  wrapper.innerHTML = visitTemplate(visitCount).trim();
  const card = wrapper.firstElementChild;
  $('#visits').append(card);
  visitCount += 1;
  updateVisitTitles();
}

function refreshVisitLabels(card) {
  $$('[data-i18n]', card).forEach((node) => { node.textContent = t(node.dataset.i18n); });
  $$('label', card).forEach((label) => {
    const field = label.querySelector('[data-field]');
    if (field && label.querySelector('[data-i18n]')) field.setAttribute('aria-label', label.querySelector('[data-i18n]').textContent);
  });
  updateVisitTitles();
}

function updateVisitTitles() {
  const cards = $$('.visit-card', $('#visits'));
  cards.forEach((card, index) => {
    $('[data-visit-title]', card).textContent = `${t('visit')} ${index + 1}`;
    const removeButton = $('.remove-visit', card);
    if (removeButton) removeButton.disabled = cards.length <= 1;
  });
}

function collectForm() {
  const visits = $$('.visit-card', $('#visits')).map((card) => {
    const val = (key) => $(`[data-field="${key}"]`, card)?.value ?? '';
    return {
      date: val('date'), total: val('total'), bulbar: val('bulbar'), respiratory: val('respiratory'),
      vc: val('vc'), vcType: val('vcType'), weight: val('weight'), weightUnit: val('weightUnit'),
      q3: val('q3'), r3: val('r3'), q5b: val('q5b') === 'yes',
      vni: $('[data-field="vni"]', card)?.checked ?? false,
      autoinforme: $('[data-field="autoinforme"]', card)?.checked ?? false,
    };
  });
  return {
    age: $('#age').value, sex: $('#sex').value, onset: $('#onset').value,
    onsetMonths: $('#onset-months').value, visits,
  };
}

function validate(values) {
  if (!Array.isArray(values?.visits) || values.visits.length === 0
      || values.visits.some((visit) => !visit || typeof visit.date !== 'string')) return t('dateRequired');
  const dates = values.visits.map((visit) => visit.date);
  if (!dates.length || dates.some((date) => !date || Number.isNaN(Date.parse(`${date}T12:00:00Z`)))) return t('dateRequired');
  const today = new Date().toISOString().slice(0, 10);
  if (dates.some((date) => date > today)) return t('dateRequired');
  const age = Number(values.age);
  if (values.age === '' || !Number.isFinite(age) || age < 18 || age > 100 || values.sex === '') return t('ageRange');
  const duration = Number(values.onsetMonths);
  if (values.onsetMonths !== '' && (!Number.isFinite(duration) || duration <= 0)) return t('durationRange');
  return null;
}

function formatPercent(value) {
  if (!Number.isFinite(value)) return '—';
  const percent = value * 100;
  if (percent > 0 && percent < 0.5) return '<1 %';
  return `${Math.round(percent)} %`;
}
function displayValue(value, digits = 1) {
  return value === null || value === undefined || !Number.isFinite(value)
    ? t('missing') : new Intl.NumberFormat(language === 'ca' ? 'ca-ES' : 'es-ES', { maximumFractionDigits: digits }).format(value);
}
function onsetName(value) { return t(value === 'bulbar' ? 'onsetBulbar' : value === 'limb' ? 'onsetLimb' : 'onsetUnknown'); }

function showPanel(name) {
  $$('.step').forEach((button) => {
    const active = button.dataset.panel === name;
    button.classList.toggle('active', active);
    if (active) button.setAttribute('aria-current', 'step'); else button.removeAttribute('aria-current');
  });
  $$('.panel').forEach((panel) => {
    const active = panel.id === `panel-${name}`;
    panel.hidden = !active;
    panel.classList.toggle('active', active);
  });
  const heading = $(`#panel-${name} h2`);
  if (heading) {
    heading.setAttribute('tabindex', '-1');
    heading.focus({ preventScroll: true });
  }
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function calculate() {
  const values = collectForm();
  const issue = validate(values);
  if (issue) throw new Error(issue);
  const derived = deriveVisitInputs(values, model);
  if (!derived.derived.applies) return { applicabilityKey: 'eventAlready', applicabilityError: t('eventAlready'), derived };
  if (derived.values.respiratoria === null) return { applicabilityKey: 'needFunction', applicabilityError: t('needFunction'), derived };
  return { values: derived.values, derived, risks: predictCif(model, derived.values), formValues: values };
}

function renderHorizons(risks) {
  const labels = { 3: t('months3'), 6: t('months6'), 12: t('months12') };
  $('#horizons').innerHTML = [3, 6, 12].map((month) => {
    const value = risks[month].respiracion_antes_o_a_la_vez;
    return `<article class="card horizon-card"><span>${labels[month]} · ${t('combined')}</span><strong>${formatPercent(value)}</strong><small>${t('per100').replace('{n}', Math.round(value * 100))}</small></article>`;
  }).join('');
}

function renderOutcomes(risks) {
  const six = risks[6];
  const showDeath = $('#show-death').checked;
  const rows = [
    ['gastroFirst', six.solo_gastrostomia], ['vniFirst', six.solo_vni], ['both', six.ambos],
    ['noEvent', six.sin_evento], ...(showDeath ? [['death', six.muerte]] : []),
  ];
  $('#outcomes').innerHTML = rows.map(([label, value]) => `<div class="outcome"><span>${t(label)}</span><strong>${formatPercent(value)}</strong></div>`).join('');
  $('#death-note').hidden = showDeath;
}

function detailsList(items) {
  return `<dl class="detail-list">${items.map(([label, value]) => `<dt>${label}</dt><dd>${value}</dd>`).join('')}</dl>`;
}

function renderClinical(result) {
  const { values, derived } = result;
  const { current, visits } = derived;
  const inputItems = [
    [t('age'), displayValue(values.edad, 0)], [t('sex'), values.sexo_mujer === null ? t('notRecorded') : values.sexo_mujer ? t('sexWoman') : t('sexMan')],
    [t('onset'), onsetName(values.inicio_bulbar)], [t('bulbar'), displayValue(values.bulbar, 0)],
    [t('respiratory'), displayValue(values.respiratoria, 0)], [t('vc'), `${displayValue(values.vc)} ${values.vc_tipo ? `(${values.vc_tipo})` : ''}`],
    [t('weightChange'), displayValue(values.peso_pct_cambio)], [t('deltaFs'), displayValue(values.dfs, 2)],
    [t('bulbarSlope'), displayValue(values.pend_bulbar, 2)], [t('vcSlope'), displayValue(values.pend_vc, 2)],
    [t('symptomDurationAtIndex'), displayValue(values.meses_desde_inicio)],
    [t('visitDate'), new Intl.DateTimeFormat(language === 'ca' ? 'ca-ES' : 'es-ES').format(new Date(`${current.date}T12:00:00`))],
  ];
  const derivedItems = [
    [t('firstVisitMonth'), displayValue(derived.visitMonth)],
    [t('symptomDurationAtIndex'), displayValue(derived.onsetMonthsAtVisit)],
    [t('weightChange'), displayValue(derived.weightPctChange)], [t('deltaFs'), displayValue(derived.dfs, 2)],
    [t('bulbarSlope'), displayValue(derived.bulbarSlope, 2)], [t('vcSlope'), displayValue(derived.vitalCapacitySlope, 2)],
    [t('vc'), `${displayValue(derived.vitalCapacity)} ${derived.vitalCapacityType ? `(${derived.vitalCapacityType})` : ''}`],
    [t('observedVisits'), `${visits.length}`],
  ];
  const onsetMonths = Number($('#onset-months').value);
  const warningTexts = describeWarnings(derived.warnings);
  $('#clinical-content').innerHTML = `
    <article class="card clinical-card"><h3>${t('inputsUsed')}</h3>${detailsList(inputItems)}</article>
    <article class="card clinical-card"><h3>${t('derivedTitle')}</h3>${detailsList(derivedItems)}</article>
    <article class="card clinical-card"><h3>${t('applicability')}</h3><p>${t('eligible')}</p><p class="small-note">Q3, Q5b, R3 y las casillas de tratamiento son criterios operativos de eventos en PRO-ACT, no recomendaciones clínicas.</p>${warningTexts.length ? `<ul>${warningTexts.map((warning) => `<li>${warning}</li>`).join('')}</ul>` : ''}</article>
    <article class="card clinical-card"><h3>${t('modelMethod')}</h3>${detailsList([[t('modelMethod'), model.metodo_ajuste], [t('modelRef'), 'modelo_web.json · SHA-256 verificado'], [t('duration'), `${displayValue(onsetMonths)} ${t('months')}`]])}</article>`;
}

function describeWarnings(warnings = []) {
  return warnings.map((warning) => {
    const source = model.avisos.find((item) => item.codigo === warning.codigo);
    if (source?.texto?.[language]) return source.texto[language];
    if (warning.codigo === 'dato_antiguo') return language === 'ca'
      ? 'La darrera mesura de capacitat vital o pes és massa antiga per utilitzar-la.'
      : 'La última medición de capacidad vital o peso es demasiado antigua para utilizarla.';
    if (warning.codigo === 'pendiente_no_calculable') return language === 'ca'
      ? 'No hi ha prou mesures recents per calcular una pendent.'
      : 'No hay suficientes medidas recientes para calcular una pendiente.';
    return warning.codigo;
  });
}

function renderPrint(result) {
  const six = result.risks[6];
  const deathText = $('#show-death').checked ? `<li>${t('death')}: ${formatPercent(six.muerte)}</li>` : '';
  const deathNote = $('#show-death').checked ? '' : `<p>${t('deathHidden')}</p>`;
  $('#print-summary').innerHTML = `<p class="eyebrow">${t('sharedStep')} · PRO-ACT</p><h2>${t('sharedTitle')}</h2><p>${t('mainQuestion')} · ${t('months6')}: <strong>${formatPercent(six.respiracion_antes_o_a_la_vez)}</strong></p><ul><li>${t('gastroFirst')}: ${formatPercent(six.solo_gastrostomia)}</li><li>${t('vniFirst')}: ${formatPercent(six.solo_vni)}</li><li>${t('both')}: ${formatPercent(six.ambos)}</li><li>${t('noEvent')}: ${formatPercent(six.sin_evento)}</li>${deathText}</ul>${deathNote}<p>${t('notNeed')}</p><p>${t('q1')} · ${t('q2')}</p>`;
}

function renderResult(result) {
  currentResult = result;
  $$('.step').forEach((button) => { button.disabled = false; });
  const notice = $('#applicability');
  const content = $('#shared-content');
  if (result.applicabilityError) {
    notice.hidden = false;
    notice.classList.add('error');
    notice.textContent = result.applicabilityKey ? t(result.applicabilityKey) : result.applicabilityError;
    $('#missing-data-note').hidden = true;
    content.hidden = true;
    $('#clinical-content').innerHTML = `<article class="card clinical-card"><h3>${t('applicability')}</h3><p>${notice.textContent}</p><p class="small-note">${t('limitNotice')}</p></article>`;
    showPanel('shared');
    return;
  }
  notice.hidden = true;
  notice.classList.remove('error');
  const missingNote = $('#missing-data-note');
  const missingKeys = ['vc', 'peso_pct_cambio', 'dfs', 'pend_bulbar', 'pend_vc', 'edad', 'meses_desde_inicio'];
  const anyMissing = missingKeys.some((key) => result.values[key] === null);
  missingNote.textContent = result.values.dfs === null ? t('missingDfs') : t('missingInputs');
  missingNote.hidden = !anyMissing;
  content.hidden = false;
  const warnings = describeWarnings(result.derived.warnings);
  if (warnings.length) {
    missingNote.textContent = warnings.join(' ');
    missingNote.hidden = false;
  }
  $('#primary-risk').textContent = formatPercent(result.risks[6].respiracion_antes_o_a_la_vez);
  $('#primary-horizon').textContent = t('months6');
  renderHorizons(result.risks);
  renderOutcomes(result.risks);
  renderClinical(result);
  renderPrint(result);
  showPanel('shared');
}

function wireEvents() {
  $('#language').addEventListener('change', (event) => setLanguage(event.target.value));
  $('#add-visit').addEventListener('click', addVisit);
  $('#visits').addEventListener('click', (event) => {
    const removeButton = event.target.closest('.remove-visit');
    if (!removeButton) return;
    const cards = $$('.visit-card');
    if (cards.length > 1) removeButton.closest('.visit-card')?.remove();
    updateVisitTitles();
  });
  $('#visit-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const error = $('#form-error');
    error.hidden = true;
    if (!model) {
      error.textContent = t('modelLoadError');
      error.hidden = false;
      return;
    }
    try { renderResult(calculate()); }
    catch (exception) { error.textContent = exception.message || t('calculationError'); error.hidden = false; }
  });
  $('#show-death').addEventListener('change', () => { if (currentResult?.risks) { renderOutcomes(currentResult.risks); renderPrint(currentResult); } });
  $('#print-button').addEventListener('click', () => window.print());
  $$('.step').forEach((button) => button.addEventListener('click', () => { if (!button.disabled) showPanel(button.dataset.panel); }));
  $$('[data-go]').forEach((button) => button.addEventListener('click', () => showPanel(button.dataset.go)));
}

async function start() {
  wireEvents();
  addVisit();
  try {
    const [response, checksumResponse] = await Promise.all([
      fetch(MODEL_URL, { cache: 'no-store' }),
      fetch(`${MODEL_URL}.sha256`, { cache: 'no-store' }),
    ]);
    if (!response.ok || !checksumResponse.ok) throw new Error('model load failed');
    const bytes = await response.arrayBuffer();
    const checksumText = await checksumResponse.text();
    const expected = checksumText.trim().split(/\s+/)[0].toLowerCase();
    const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))]
      .map((byte) => byte.toString(16).padStart(2, '0')).join('');
    if (digest !== expected) throw new Error('model checksum mismatch');
    model = JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    $('#form-error').textContent = t('modelLoadError');
    $('#form-error').hidden = false;
  }
}

start();

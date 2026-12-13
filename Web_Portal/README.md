# EstELA · Looking ahead, together

EstELA is a research portal for conversations about breathing and nutrition in ALS. It uses the [seven-input XGBoost model](../XGBoost_7v/README.md) and builds on the [multinomial regression portal](../MLR_19v/web/). Clinicians can enter a visit, review estimated first events at 3, 6 and 12 months with patients and families, and download a clinical report with charts.

## Standalone HTML

Open the repository’s [EstELA.html](../EstELA.html) in a browser after downloading it. To regenerate this file after changing the portal, install dependencies with `npm ci` and run `node scripts/export-html.mjs` from this directory.

## Run locally

Use Node.js 22.22.2 or later in the 22.x series. From this directory, run:

```bash
npm ci
npm run dev
```

Open the local URL printed by Vite. Choose **Try fictional cases** to explore six synthetic histories. The language selector supports English, Spanish and Catalan and preserves the selected visit. Reports use the active language.

To build and preview the static site:

```bash
npm run build
npm run preview
```

## How estimation works

The browser verifies the SHA-256 fingerprint of the bundled model in `model/xgboost/` and calculates monthly probabilities through month 12. It uses the exported feature order, eligibility rules, training medians and scaling parameters. The form accepts a single visit or a history. Vital capacity and weight are optional and the interface identifies imputed inputs. Visit data stays in the browser tab.

## Interpretation

The estimates describe treatments and events recorded in PRO-ACT clinical trials. Internal evaluation is available in the [model summary](model/resultados/resumen_xgboost.json). External validation is pending. See the [limitations](model/textos/limitaciones_en.json) before interpreting a result.

# Predicció dinàmica de gastrostomia i insuficiència respiratòria en l'ELA

**bitsxLaMarató 2026 · Repte 1**  
Model multistat de riscos competitius amb dades PRO-ACT i aplicació clínica.

## 1. Resum executiu

Hem construït un model dinàmic que, a **cada visita**, estima:

1. la probabilitat que la persona necessiti **gastrostomia (PEG)**;
2. la probabilitat que aparegui **insuficiència respiratòria / VNI**;
3. quin dels dos esdeveniments arriba **primer**;
4. el risc de **mort** com a esdeveniment competitiu;
5. què passa **després** de la PEG o de la VNI.

El model s'entrena amb PRO-ACT i es valida amb partició per pacient. La
discriminació a 180 dies és bona per a PEG (AUC 0,831) i moderada per a NIV
primer (AUC 0,704); els riscos es calibren amb una capa isotònica validada de
manera creuada. L'aplicació Streamlit permet explorar pacients reals de la
cohort, canviar de visita, fer escenaris i veure els factors que empenyen el
risc.

## 2. Problema clínic i definicions

La gastrostomia i la VNI són decisions clíniques amb un fort component de
preferències, pràctica assistencial i moment. L'objectiu no és predir un
esdeveniment biològic pur, sinó **anticipar la necessitat de cuidado** per
facilitar una decisió compartida.

Definicions operatives (guia del repte):

- **PEG**: `Q3_Swallowing <= 1` o `Q5b_Cutting_with_Gastrostomy` informat.
- **NIV / insuficiència respiratòria**: `R3_Respiratory_Insufficiency <= 3`.
- **Mort**: registre `F_PROACT_DEATHDATA.csv` (deduplicat per `subject_id`).

Temps zero: la data de la visita ALSFRS-R. Els esdeveniments s'assignen
estrictament **després** de la visita; no s'utilitza informació futura.

## 3. Cohort

- 6.144 pacients amb visites on `Q3` i `R3` són conegudes.
- 53.705 landmarks candidats.
- 37.395 landmarks en estat 0 amb seguiment vàlid per entrenar el primer pas.
- Estats: 40.595 / 3.817 / 6.363 / 2.930 (0–3) abans del filtre de seguiment;
  37.395 / 3.357 / 5.480 / 2.427 després.
- Esdeveniments observats: 1.515 pacients amb PEG, 1.867 amb NIV, 1.098 amb mort.
- Follow-up median: 174 dies.

![Distribució per estat](artifacts/figures/fig_state_distribution.png)

## 4. Mètode

### 4.1 Model multistat

A cada visita es defineix l'estat clínic actual:

- **0**: sense PEG ni NIV.
- **1**: només PEG.
- **2**: només NIV.
- **3**: PEG i NIV.

Per a cada estat s'entrena un **LightGBM multiclasse** sobre una expansió
mensual de persones-període (24 mesos). La variable de sortida és el proper
esdeveniment (PEG, NIV, tots dos, mort) o cap esdeveniment. Els hazards mensuals
es transformen en **CIF causa-específiques**:

`CIF_c(t) = Σ_k S(k−1) · h_c(k)`

Aquesta formulació permet actualitzar el risc a cada visita i condicionar-lo a
l'estat clínic, que és exactament el que demana el repte: predicció dinàmica i
riscos competitius.

### 4.2 Variables

105 variables: edat, sexe, lloc d'inici, temps des de l'inici/diagnòstic,
ALSFRS-R total i dominis, pendents a 90/180 dies, mínims, FVC/SVC, pes/BMI,
constants vitals, NfL, analítiques, grip i temps des de PEG/NIV. Les variables
derivades només fan servir visites anteriors o la visita actual; no mitjanes
futures. No s'inclouen els indicadors de tractament que defineixen
l'esdeveniment (`Q5b`, item 12 com a tractament).

### 4.3 Validació

- **5 folds GroupKFold per pacient** (cap pacient als dos costats).
- AUC a 180 dies amb casos complets i amb IPCW.
- Brier score i C-index IPCW.
- Taules de calibratge per decils a cada horitzó.
- Corbes de decisió (DCA).
- Calibratge per subgrups: edat, sexe, inici bulbar/limbar i funció bulbar.
- **Capa de calibratge isotònic** per estat, causa i horitzó (3, 6, 12, 24
  mesos), ajustada de manera creuada per evitar optimisme.

### 4.4 Línia base

Regressió logística amb edat, puntuació bulbar, FVC % predita, ALSFRS total i
temps des de l'inici, amb imputació per mediana. Serveix per comprovar que el
model aporta valor més enllà de predictors simples.

## 5. Resultats

### 5.1 Discriminació a 180 dies

| Estat | Esdeveniment | Model | Baseline |
|---|---|---:|---:|
| 0 | PEG primer | **0,831** | 0,824 |
| 0 | NIV primer | **0,704** | 0,618 |
| 0 | Qualsevol PEG | **0,809** | 0,791 |
| 0 | Qualsevol NIV | **0,713** | 0,626 |
| 1 (PEG) | Proper NIV | **0,691** | 0,625 |
| 1 (PEG) | Mort | 0,702 | **0,722** |
| 2 (NIV) | Proper PEG | **0,742** | 0,713 |
| 2 (NIV) | Mort | **0,725** | 0,646 |
| 3 (PEG+NIV) | Mort | **0,719** | 0,555 |

El model supera la línia base en gairebé tots els escenaris. L'excepció és la
mort després de PEG (estat 1), on la línia base és lleugerament millor; ho
reportem explícitament per no amagar-ho.

![Model vs baseline](artifacts/figures/fig_auc_comparison.png)

### 5.2 Calibratge

Els riscos crus del LightGBM eren massa extrems en els decils alts. La capa
isotònica validada de manera creuada redueix aquesta sobreconfiança i millora
el Brier. Les corbes de calibratge resultants se situen properes a la diagonal,
amb més incertesa en els extrems (pocs pacients i censura).

![Calibratge](artifacts/figures/fig_calibration_panels.png)

### 5.3 Utilitat clínica

A la DCA per a qualsevol PEG (estat 0), el benefici net és positiu per a
llindars ≥ 0,20 i supera clarament el "tractar tothom" (que és negatiu en
aquests llindars). Per exemple, a 0,20: benefici net 0,037 vs −0,048.

### 5.4 Equitat

L'anàlisi per subgrups mostra diferències de calibratge entre inici bulbar i
limbar, edat i sexe. El model no s'ha d'usar per decidir accessos sense revisar
aquestes diferències en la població local.

![Subgrups](artifacts/figures/fig_subgroups_state0.png)

### 5.5 Exemples dinàmics

![Trajectòries](artifacts/figures/fig_example_trajectories.png)

## 6. Aplicació clínica

`streamlit run app.py` permet:

- seleccionar un pacient d'exemple i qualsevol visita;
- veure riscos a 6 mesos i corbes a 24 mesos;
- modificar FVC, pes, funció bulbar i respiratòria;
- veure les contribucions locals del model;
- simular el pas següent després de PEG o NIV;
- consultar calibratge, AUC/Brier, DCA i subgrups.

L'eina és un **prototip de recerca**. No substitueix el judici clínic ni les
preferències del pacient.

## 7. Biaixos i limitacions

1. **Etiqueta = decisió, no necessitat.** PEG i NIV depenen de pràctica,
   país, època i preferències. El model aprèn el que es va fer, no
   necessàriament el que caldria.
2. **Censura informativa.** Qui empitjora pot abandonar el seguiment; IPCW
   ajuda, però no elimina el biais.
3. **Censura per intervals.** Les visites són irregulars; l'hazard mensual és
   una aproximació discreta.
4. **Població PRO-ACT.** Cohorte observacional, majoritàriament de centres
   especialitzats; no és representativa de tota l'ELA.
5. **Validació externa pendent.** No hi ha validació prospectiva ni en una
   altra població.
6. **Variables definidores.** Els ítems funcionals Q3/R3 s'usen només en el
   seu valor pre-esdeveniment; els indicadors de tractament no s'usen com a
   predictors.
7. **Calibratge local.** La capa isotònica s'ha d'ajustar al centre abans de
   fer servir llindars clínics.

## 8. Ètica i desplegament

- Transparència: contribucions locals i calibratge visibles.
- No automatitzar decisions: el model ha de donar suport a la conversa.
- Revisar equitat per subgrups i accessibilitat.
- Registrar la versió del model, la data i les variables usades.
- Validació externa i prospectiva abans de qualsevol ús assistencial.

## 9. Reproducció

```bash
pip install -r requirements.txt
PYTHONPATH=src python3 src/build_dataset.py
PYTHONPATH=src python3 src/train.py --states 0,1,2,3 --rounds 100 --rounds0 100 --splits 5
LD_LIBRARY_PATH=/home/zhipeng/anaconda3/lib PYTHONPATH=src python3 src/make_report_assets.py
streamlit run app.py
```

Tots els artefactes (models, OOF, taules de calibratge, mètriques i figures) es
regeneren a `artifacts/`.

## 10. Properes passes

1. Validació externa en una cohort independent (per exemple, un registre
   europeu o una cohort hospitalària).
2. Calibratge per centre i per època.
3. Avaluació prospectiva de l'impacte en decisions i en temps fins a PEG/NIV.
4. Integració de preferències del pacient i de decisions compartides.
5. Anàlisi de sensibilitat excloent del tot Q3/R3 i comparació de polítiques
   de llindar.

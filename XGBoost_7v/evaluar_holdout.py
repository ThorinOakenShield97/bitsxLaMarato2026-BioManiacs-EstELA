"""Test interno PRO-ACT. No ajusta modelos ni umbrales."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score, average_precision_score
import data
from predict import ROOT, FEATURES, LABELS, Model
from train import observed, evaluate


def intervalos(v, use, y, p, w):
    """Bootstrap agrupado por paciente, recalculando la censura en cada muestra."""
    ids = pd.factorize(v.id)[0]
    n = ids.max()+1
    t = v.time.to_numpy()
    days, rev = np.unique(t, return_inverse=True)
    end = np.searchsorted(days, 6*data.MONTH, side="right")
    all_days = np.zeros((n,len(days)))
    cens = np.zeros_like(all_days)
    np.add.at(all_days, (ids,rev), 1)
    np.add.at(cens, (ids,rev), v.y.to_numpy()==0)
    rng = np.random.default_rng(data.SEED)
    ranks = [np.unique(p[:,k],return_inverse=True)[1] for k in range(5)]
    loss = ((np.eye(5)[y]-p)**2).sum(1)
    batches = []
    for batch in range(40):
        counts = rng.multinomial(n, np.full(n,1/n), size=50)
        if batch==0:
            counts = np.vstack([np.ones(n),counts])
        risk = (counts@all_days)[:,::-1].cumsum(1)[:,::-1]
        g = (1-(counts@cens)[:,:end]/risk[:,:end]).cumprod(1)
        g = np.column_stack([np.ones(len(counts)),g])
        wt = counts[:,ids[use]]/g[:,np.where(y==0,end,rev[use])]
        if batch==0:
            np.testing.assert_allclose(wt[0],w)
        auc = []
        for k,r in enumerate(ranks):
            pos = np.zeros((len(counts),r.max()+1))
            neg = np.zeros_like(pos)
            for mask,arr in [(y==k,pos),(y!=k,neg)]:
                np.add.at(arr.T,r[mask],wt[:,mask].T)
            auc.append((pos*(neg.cumsum(1)-.5*neg)).sum(1)/(pos.sum(1)*neg.sum(1)))
        batches.append(np.column_stack([wt@loss/wt.sum(1),np.mean(auc,axis=0),*auc]))
    scores = np.vstack(batches)
    assert len(scores)==2001 and np.isfinite(scores).all()
    return pd.DataFrame(dict(metrica=['brier','auc_macro']+['auc_'+k for k in LABELS],
                             valor=scores[0],inf=np.quantile(scores[1:],.025,axis=0),
                             sup=np.quantile(scores[1:],.975,axis=0)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    args = parser.parse_args()
    data.DATA = args.csv
    visits,e = data.cohort()
    assert data.fingerprint(e)=='08d20fc481d73c6b3c0079fbf1400252d06137347b54d2158ec8356e36bf9adf'
    test = e[e.grupo=='test']
    frame = data.build(visits,test)
    assert len(test)==frame.id.nunique()==1717 and not frame.id.isin(e.index[e.grupo=='train']).any()
    model = Model()
    cuts = np.array(model.cfg['thresholds_6m'])
    assert np.array_equal(cuts,[.315,.22,.075,.135])
    probs = model.risks(frame[FEATURES])
    assert np.allclose(probs.sum(2),1) and np.all(probs>=0)
    tables,ci,matrices,rules,byclass = [],[],[],[],[]
    for name,mask in [('primera',frame.day==frame['first']),('dinamica',frame.day.notna())]:
        v = frame[mask]
        pv = probs[mask]
        results = evaluate(v,pv)
        results['analisis'] = name
        results['visitas_sin_desenlace_conocido'] = len(v)-results.visitas
        tables.append(results)
        use,y,w = observed(v,6)
        if name=='primera':
            assert np.bincount(y).tolist()==[1081,97,187,20,15]
        p = pv[use,5]
        ic = intervalos(v,use,y,p,w)
        ic['analisis'] = name
        np.testing.assert_allclose(ic.valor,results.loc[results.meses==6,ic.metrica].to_numpy()[0])
        ci.append(ic)
        for k,label in enumerate(LABELS):
            byclass.append([name,label,sum(y==k),roc_auc_score(y==k,p[:,k],sample_weight=w),
                            average_precision_score(y==k,p[:,k],sample_weight=w),
                            np.average(y==k,weights=w),np.average(p[:,k],weights=w)])
        ratios = p[:,1:]/cuts
        for rule,hat in [('argmax',p.argmax(1)),('umbrales',np.where(ratios.max(1)>=1,1+ratios.argmax(1),0))]:
            cm = confusion_matrix(y,hat,labels=range(5))
            rules.append([name,rule,f1_score(y,hat,average='macro',sample_weight=w),
                          cm[1:,1:].sum(),cm[1:,0].sum(),cm[0,1:].sum(),cm[0,0],cm.diagonal()[1:].sum()])
            for k,label in enumerate(LABELS):
                matrices.append([name,rule,label,*cm[k]])
    out = ROOT/'internal_holdout'
    out.mkdir(exist_ok=True)
    for name,df in [('metricas',pd.concat(tables)),('ic_6m',pd.concat(ci)),
        ('clases_6m',pd.DataFrame(byclass,columns=['analisis','clase','casos','auc','ap','frecuencia_ipcw','riesgo_medio_ipcw'])),
        ('reglas_6m',pd.DataFrame(rules,columns=['analisis','regla','f1_macro_ipcw','alertas_con_evento','eventos_sin_alerta','falsas_alertas','sin_evento_sin_alerta','tipo_evento_correcto'])),
        ('matrices_6m',pd.DataFrame(matrices,columns=['analisis','regla','real',*LABELS]))]:
        df.to_csv(out/(name+'.csv'),index=False,float_format='%.7f')
        print(df.round(5).to_string(index=False))

if __name__=='__main__':
    main()

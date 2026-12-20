"""Verificações automatizadas básicas dos arquivos produzidos."""
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.metrics import confusion_matrix, f1_score
P=Path(__file__).resolve().parent
d=pd.read_csv(P/'dados/telemetria_sintetica.csv',parse_dates=['timestamp'])
t=pd.read_csv(P/'resultados/predicoes_teste.csv')
m=pd.read_csv(P/'resultados/metricas.csv')
assert len(d)==40320 and d.setor.nunique()==8
assert not d.duplicated(['setor','timestamp']).any()
assert np.allclose(d.entrada_real_m3,d.saida_real_m3+d.consumo_real_m3+d.perda_fundo_m3+d.vazamento_extra_m3,atol=1e-6)
assert (d.vazamento==(d.vazamento_extra_m3>0)).all()
a,b,c=[d.loc[d.particao==p,'timestamp'] for p in ['treino','validacao','teste']]
assert a.max()<b.min()<b.max()<c.min()
assert (d.loc[d.evento_id>=0].groupby('evento_id').particao.nunique()==1).all()
ok=t.valido
assert len(t)==11520 and ok.sum()==11429
assert t.loc[~ok,'alerta_Original 15%'].isna().all()
# CSV is stored with 8 decimals; no case is close enough to cause threshold rounding.
assert (t.loc[ok,'alerta_Original 15%']==(t.loc[ok,'perda_relativa']>.15)).all()
for _,row in m.iterrows():
    k=row.modelo
    p=t.loc[ok,'alerta_'+k]
    tn,fp,fn,tp=confusion_matrix(t.loc[ok,'vazamento'],p,labels=[0,1]).ravel()
    assert (tn,fp,fn,tp)==(row.vn,row.fp,row.fn,row.vp)
    assert np.isclose(f1_score(t.loc[ok,'vazamento'],p),row.f1)
print('OK: balanço, partições, chave temporal, rótulos e métricas verificados.')

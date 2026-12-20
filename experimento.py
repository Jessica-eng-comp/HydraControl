"""HydraControl 2.0 — estudo piloto sintético reproduzível, não dados operacionais.
Execute: python experimento.py. Todos os volumes estão em m³ por intervalo de 1 h.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (precision_score, recall_score, f1_score,
    confusion_matrix, average_precision_score, precision_recall_curve)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'resultados'; DATA=ROOT/'dados'
OUT.mkdir(exist_ok=True); DATA.mkdir(exist_ok=True)
SEED=20172026
SETORES=8
DUR={'treino':120,'validacao':30,'teste':60}
MODELOS=['Original 15%', 'Estatístico calibrado','Isolation Forest','LOF','Random Forest']

def simular():
    """Gera balanço verdadeiro, depois erros independentes nos três medidores.
    Eventos não se sobrepõem por setor; blocos independentes e cronológicos.
    """
    rng=np.random.default_rng(SEED)
    setor_params=[(rng.uniform(13,35),rng.uniform(.15,.65),rng.uniform(.025,.075),
                   rng.uniform(.012,.035)) for _ in range(SETORES)]
    frames=[]; ev_id=0; dia_inicio=0
    for split,days in DUR.items():
        n=days*24
        times=pd.date_range(pd.Timestamp('2026-01-01')+pd.Timedelta(days=dia_inicio),periods=n,freq='h')
        dia_inicio+=days
        h=times.hour.to_numpy(); dow=times.dayofweek.to_numpy()
        for j,(base,exit_frac,bg_frac,err) in enumerate(setor_params):
            # Dois picos diários e redução noturna; variação semanal e diária
            profile=.40+.65*np.exp(-((h-8)/3.0)**2)+.80*np.exp(-((h-19)/3.8)**2)
            dayfactor=np.repeat(rng.lognormal(0,.13,days),24)
            demanda=base*profile*dayfactor*np.where(dow>=5,1.10,1)*rng.lognormal(0,.09,n)
            saida=base*exit_frac*(.55+.45*profile)*rng.lognormal(0,.09,n)
            bg=base*bg_frac*rng.lognormal(0,.14,n)
            extra=np.zeros(n); bias=np.zeros(n); peak=np.zeros(n); scenario=np.full(n,'normal',object)
            event=np.full(n,-1,dtype=int)
            # Cada bloco de 72 horas pode receber um cenário, com duração de 4 a 24 horas.
            # Rótulo deriva da variável física extra, não da regra de 15%.
            for start in range(12,n-36,72):
                if rng.random()>.85: continue
                k=start+int(rng.integers(0,20)); dur=int(rng.integers(4,25)); sl=slice(k,k+dur)
                typ=rng.choice(['pequeno','moderado','grande','progressivo','pico_consumo','erro_sensor'],p=[.25,.15,.10,.15,.18,.17])
                scenario[sl]=typ
                if typ in ('pequeno','moderado','grande','progressivo'):
                    ev_id+=1; event[sl]=ev_id
                    if typ=='progressivo': extra[sl]=base*np.linspace(.008,rng.uniform(.10,.24),dur)
                    else:
                        lo,hi={'pequeno':(.015,.075),'moderado':(.075,.18),'grande':(.18,.40)}[typ]
                        extra[sl]=base*rng.uniform(lo,hi)*rng.lognormal(0,.06,dur)
                elif typ=='pico_consumo':
                    peak[sl]=demanda[sl]*rng.uniform(.3,.85)
                else:
                    # Falha de leitura que pode imitar uma perda; não é vazamento.
                    bias[sl]=rng.choice([-1,1])*base*rng.uniform(.04,.18)
            demanda+=peak
            entrada=demanda+saida+bg+extra
            # Desvio lento + ruído heteroscedástico; todas as leituras são não negativas.
            drift=np.cumsum(rng.normal(0,.00025,n)).clip(-.035,.035)
            S1=np.maximum(.001,entrada*(1+drift+rng.normal(0,err,n))+bias)
            S2=np.maximum(0,saida*(1+rng.normal(0,err,n)))
            H=np.maximum(0,demanda*(1+rng.normal(0,err,n)))
            # Ausência de uma medida; não se inventa balanço a partir dela.
            miss=rng.random(n)<.008
            columns=rng.integers(0,3,n)
            for col,a in enumerate([S1,S2,H]): a[miss&(columns==col)]=np.nan
            frames.append(pd.DataFrame(dict(timestamp=times,setor=f'S{j+1:02}',particao=split,
              entrada_m3=S1,saida_m3=S2,consumo_m3=H,cenario=scenario,
              evento_id=event,vazamento_extra_m3=extra,perda_fundo_m3=bg,
              entrada_real_m3=entrada,saida_real_m3=saida,consumo_real_m3=demanda,
              vazamento=(extra>0).astype(int))))
    df=pd.concat(frames,ignore_index=True).sort_values(['setor','timestamp']).reset_index(drop=True)
    assert np.allclose(df.entrada_real_m3,df.saida_real_m3+df.consumo_real_m3+df.perda_fundo_m3+df.vazamento_extra_m3)
    return df

def atributos(df):
    df=df.copy()
    df['valido']=df[['entrada_m3','saida_m3','consumo_m3']].notna().all(axis=1)&(df.entrada_m3>0)
    df['residuo_m3']=df.entrada_m3-df.saida_m3-df.consumo_m3
    df['perda_relativa']=df.residuo_m3/df.entrada_m3
    df['hora']=df.timestamp.dt.hour
    df['seno_hora']=np.sin(2*np.pi*df.hora/24); df['cosseno_hora']=np.cos(2*np.pi*df.hora/24)
    # Aprendizado de perfil APENAS em treino sem vazamento adicional.
    normal=df[(df.particao=='treino')&(df.vazamento==0)&df.valido]
    stats=normal.groupby(['setor','hora']).residuo_m3.agg(mediana='median',q25=lambda x:x.quantile(.25),q75=lambda x:x.quantile(.75)).reset_index()
    df=df.merge(stats,on=['setor','hora'],how='left',validate='many_to_one').sort_values(['setor','timestamp'])
    df['desvio_robusto']=(df.residuo_m3-df.mediana)/((df.q75-df.q25)/1.349).clip(lower=.1)
    # Janelas exclusivamente retrospectivas, reiniciadas em cada partição.
    for col in ['desvio_robusto','perda_relativa']:
        for w in [3,6]:
            df[f'{col}_media{w}']=df.groupby(['setor','particao'])[col].transform(lambda s:s.rolling(w,min_periods=1).mean())
    return df

FEATURES=['perda_relativa','residuo_m3','desvio_robusto','desvio_robusto_media3',
          'desvio_robusto_media6','perda_relativa_media3','perda_relativa_media6',
          'entrada_m3','seno_hora','cosseno_hora']

def escolher(y,scores):
    p,r,t=precision_recall_curve(y,scores)
    f=np.divide(2*p[:-1]*r[:-1],p[:-1]+r[:-1],out=np.zeros_like(t),where=(p[:-1]+r[:-1])>0)
    return float(t[np.argmax(f)])

def avaliar(df):
    tr=df[(df.particao=='treino')&df.valido].copy()
    va=df[(df.particao=='validacao')&df.valido].copy()
    te=df[df.particao=='teste'].copy()
    ok=te.valido
    normal=tr[tr.vazamento==0]
    scaler=StandardScaler().fit(normal[FEATURES])
    Xn=scaler.transform(normal[FEATURES])
    models={
      'Isolation Forest':IsolationForest(n_estimators=160,max_samples=512,random_state=SEED,n_jobs=-1).fit(Xn),
      'LOF':LocalOutlierFactor(n_neighbors=35,novelty=True,n_jobs=-1).fit(Xn),
      'Random Forest':RandomForestClassifier(n_estimators=160,max_depth=12,min_samples_leaf=8,class_weight='balanced_subsample',random_state=SEED,n_jobs=-1).fit(tr[FEATURES],tr.vazamento)
    }
    def score(name,d):
        if name=='Original 15%': return d.perda_relativa.to_numpy()
        if name=='Estatístico calibrado': return d.desvio_robusto_media3.to_numpy()
        if name=='Random Forest': return models[name].predict_proba(d[FEATURES])[:,1]
        return -models[name].score_samples(scaler.transform(d[FEATURES]))
    rows=[]; cen_rows=[]; ev_rows=[]; thresholds={}
    for name in MODELOS:
        threshold=.15 if name=='Original 15%' else escolher(va.vazamento,score(name,va))
        thresholds[name]=threshold
        ss=score(name,te[ok]); pred=ss>threshold if name=='Original 15%' else ss>=threshold
        te.loc[ok,'score_'+name]=ss
        te.loc[ok,'alerta_'+name]=pred.astype(int)
        a=te['alerta_'+name].fillna(0).astype(int)
        y=te.loc[ok,'vazamento']; yh=a[ok]
        tn,fp,fn,tp=confusion_matrix(y,yh,labels=[0,1]).ravel()
        events=te[te.evento_id>=0].groupby('evento_id')
        delays=[]
        for eid,g in events:
            detected=g[a.loc[g.index].eq(1)]
            delay=(detected.timestamp.min()-g.timestamp.min()).total_seconds()/3600 if len(detected) else np.nan
            if len(detected):delays.append(delay)
            ev_rows.append(dict(modelo=name,evento=eid,tipo=g.cenario.iloc[0],duracao_h=len(g),detectado=int(len(detected)>0),atraso_h=delay))
        rows.append(dict(modelo=name,limiar=threshold,precision=precision_score(y,yh,zero_division=0),
            recall=recall_score(y,yh),f1=f1_score(y,yh),ap=average_precision_score(y,ss),
            fpr=fp/(fp+tn),vp=tp,fp=fp,vn=tn,fn=fn,
            eventos_detectados=len(delays),eventos_total=events.ngroups,
            atraso_mediano_h=np.median(delays) if delays else np.nan))
        for typ,g in te[ok].groupby('cenario'):
            pos=g.vazamento.sum()
            cen_rows.append(dict(modelo=name,cenario=typ,n=len(g),positivos=int(pos),
                taxa_alerta=float(a.loc[g.index].mean())))
    return te,pd.DataFrame(rows),pd.DataFrame(cen_rows),pd.DataFrame(ev_rows),thresholds

def graficos(te,metrics,cen):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
    colors=['#7B8B97','#4D9E9A','#537EB8','#9B71B3','#176E91']
    fig,ax=plt.subplots(figsize=(8.1,3.7))
    vals=metrics.set_index('modelo')[['precision','recall','f1']]
    vals.plot.bar(ax=ax,color=['#7D9FAC','#26A69A','#175B7B'],width=.78)
    ax.set_ylim(0,1.07);ax.set_ylabel('Proporção');ax.set_xlabel('');ax.legend(['Precisão','Revocação','F1'],loc='upper center',ncol=3,frameon=False)
    ax.tick_params(axis='x',rotation=14);ax.grid(axis='y',alpha=.18);fig.tight_layout();fig.savefig(OUT/'comparacao.png',bbox_inches='tight');plt.close(fig)
    table=cen.pivot(index='cenario',columns='modelo',values='taxa_alerta').reindex(index=['normal','pico_consumo','erro_sensor','pequeno','moderado','grande','progressivo'],columns=MODELOS)
    fig,ax=plt.subplots(figsize=(8.4,4.2));im=ax.imshow(table,cmap='YlGnBu',vmin=0,vmax=1,aspect='auto')
    ax.set_xticks(range(len(MODELOS)),MODELOS,rotation=18,ha='right');ax.set_yticks(range(len(table)),[s.replace('_',' ') for s in table.index])
    for i in range(len(table)):
        for j in range(len(MODELOS)):
            v=table.iloc[i,j];ax.text(j,i,f'{v:.0%}',ha='center',va='center',color='white' if v>.62 else '#172b36')
    fig.colorbar(im,ax=ax,label='Taxa de alertas',fraction=.04);fig.tight_layout();fig.savefig(OUT/'cenarios.png',bbox_inches='tight');plt.close(fig)
    # Exemplo determinístico: primeiro evento pequeno do teste (não selecionado por resultado).
    first=te[te.cenario.eq('pequeno')].sort_values('timestamp').iloc[0]
    g=te[(te.setor==first.setor)&(te.timestamp.between(first.timestamp-pd.Timedelta(hours=24),first.timestamp+pd.Timedelta(hours=48)))].copy()
    x=g.timestamp
    fig,axs=plt.subplots(2,1,figsize=(8.5,5.2),sharex=True,gridspec_kw={'height_ratios':[2,1]})
    axs[0].plot(x,g.entrada_m3,label='Entrada',color='#176E91');axs[0].plot(x,g.saida_m3+g.consumo_m3,label='Saída + consumo',color='#799CA9')
    axs[0].set_ylabel('Volume horário (m³)');axs[0].legend(frameon=False,ncol=2)
    axs[1].plot(x,100*g.perda_relativa,color='#176E91',label='Perda medida');axs[1].axhline(15,color='#B95A45',ls='--',label='Limite original (15%)');axs[1].set_ylabel('Perda (%)')
    axs[1].legend(frameon=False,ncol=2)
    for ax in axs:
        for _,ev in g[g.vazamento.eq(1)].groupby('evento_id'):
            ax.axvspan(ev.timestamp.min(),ev.timestamp.max()+pd.Timedelta(hours=1),color='#edab6a',alpha=.22)
        ax.grid(alpha=.18)
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'serie.png',bbox_inches='tight');plt.close(fig)

def main():
    d=atributos(simular())
    te,metrics,cen,events,thresholds=avaliar(d)
    export=['timestamp','setor','particao','entrada_m3','saida_m3','consumo_m3','cenario','evento_id','vazamento_extra_m3','perda_fundo_m3','entrada_real_m3','saida_real_m3','consumo_real_m3','vazamento','valido','residuo_m3','perda_relativa']
    d[export].to_csv(DATA/'telemetria_sintetica.csv',index=False,float_format='%.8f')
    te.to_csv(OUT/'predicoes_teste.csv',index=False,float_format='%.8f')
    metrics.to_csv(OUT/'metricas.csv',index=False,float_format='%.8f')
    cen.to_csv(OUT/'metricas_cenario.csv',index=False,float_format='%.8f')
    events.to_csv(OUT/'eventos.csv',index=False)
    summary=d.groupby('particao',sort=False).agg(registros=('vazamento','size'),positivos=('vazamento','sum'),validos=('valido','sum'))
    summary.to_csv(OUT/'particoes.csv')
    summary_dict={'semente':SEED,'versoes':{'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__,'matplotlib':matplotlib.__version__},'limiares':thresholds}
    (OUT/'configuracao.json').write_text(json.dumps(summary_dict,indent=2,ensure_ascii=False))
    graficos(te,metrics,cen)
    print(summary.to_string());print(metrics.round(4).to_string(index=False))
    print(cen.pivot(index='cenario',columns='modelo',values='taxa_alerta').round(3).to_string())
if __name__=='__main__': main()

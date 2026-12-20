# Dicionário de dados

Os dados deste repositório são 100% sintéticos. Não contêm endereços, consumidores, registros de empresas de saneamento ou dados pessoais. Cada observação corresponde a um setor hipotético durante uma hora.

## dados/telemetria_sintetica.csv
| Campo | Descrição |
|---|---|
| timestamp | Data/hora simulada; periodicidade horária |
| setor | Identificador S01–S08 |
| particao | treino, validacao ou teste |
| entrada_m3 | Volume medido na entrada (m³ no intervalo) |
| saida_m3 | Volume medido na saída (m³ no intervalo) |
| consumo_m3 | Consumo agregado medido nos imóveis (m³ no intervalo) |
| cenario | normal, pequeno, moderado, grande, progressivo, pico_consumo ou erro_sensor |
| evento_id | Identificador de vazamento adicional; -1 se não há evento |
| vazamento_extra_m3 | Volume adicional de vazamento do simulador |
| perda_fundo_m3 | Perda de fundo simulada |
| entrada_real_m3, saida_real_m3, consumo_real_m3 | Volumes verdadeiros simulados antes dos erros de leitura |
| vazamento | Rótulo binário: 1 se há vazamento adicional |
| valido | Indicador de três leituras presentes e entrada positiva |
| residuo_m3 | entrada − saída − consumo |
| perda_relativa | resíduo / entrada |

Campos ausentes representam leitura indisponível. As variáveis verdadeiras são usadas para simulação e avaliação, não como atributos preditores.

## resultados/
- `predicoes_teste.csv`: registros de teste com atributos, pontuações e alertas por algoritmo. Alertas indefinidos indicam abstenção por leitura incompleta.
- `metricas.csv`: precisão, revocação, F1, precisão média, FPR, VP, FP, VN, FN, detecção de eventos e atraso mediano.
- `metricas_cenario.csv`: taxa de alerta e contagem de observações válidas por cenário.
- `eventos.csv`: detecção, duração e atraso por evento e modelo.
- `particoes.csv`: totais, positivos e válidos por partição.
- `configuracao.json`: versões, semente e limiares usados no estudo.
- `comparacao.png`, `cenarios.png`, `serie.png`: visualizações produzidas pela simulação.

## dashboard/dados.js
Subset dos registros de teste e tabelas de métricas em formato JSON associado à variável `window.HYDRA_DATA`. Os volumes são arredondados a cinco casas decimais para o painel. As predições inteiras e os rótulos são preservados. Gere novamente com `python scripts/gerar_dashboard.py`.

# Metodologia experimental

## Questão de pesquisa
A detecção por aprendizado de máquina identifica vazamentos adicionais melhor que a regra determinística de 15% documentada no HydraControl de 2017? A avaliação é restrita a dados sintéticos. A regra é implementada a partir das equações do projeto original.

## Balanço hídrico
Para cada setor e intervalo de uma hora, as leituras são o volume de entrada (S1), o volume de saída (S2) e a soma do consumo dos imóveis (H). O resíduo medido é R = S1 − (S2 + H). A perda relativa é p = R / S1, para S1 > 0. A referência histórica gera alerta quando p > 0,15. O resíduo também pode refletir erro de medição, perdas de fundo e outras causas. Não é uma medida direta de vazamento.

## Simulação
A semente é 20172026. Oito setores hipotéticos têm escalas de consumo entre 13 e 35 m³/h, perfis de demanda com picos matutinos e noturnos, diferenças semanais e variação aleatória. O volume real de entrada é definido pela soma de saída, consumo, perda de fundo e vazamento adicional. Ruído, deriva do sensor, desvios de leitura e ausência de medidas são modelados após o balanço verdadeiro. Os parâmetros são hipóteses do simulador e não foram calibrados com dados de concessionárias.

O rótulo positivo corresponde à presença de volume adicional de vazamento, independentemente da regra de 15%. A perda de fundo, os picos legítimos de consumo e os erros de sensor não são rotulados como vazamento adicional. Os eventos duram 4 a 24 horas e são inseridos sem sobreposição dentro dos setores.

## Preparação e avaliação cronológica
| Partição | Dias | Registros | Registros válidos |
|---|---:|---:|---:|
| Treino | 120 | 23.040 | 22.868 |
| Validação | 30 | 5.760 | 5.726 |
| Teste | 60 | 11.520 | 11.429 |

O perfil histórico (mediana e intervalo interquartil do resíduo) é estimado no treino negativo e válido por setor e hora. Os atributos incluem resíduo e perda relativa, desvio robusto, médias retrospectivas de 3 e 6 horas, entrada e hora codificada ciclicamente. Os atributos não incluem os rótulos, cenários, identificadores de eventos ou volumes verdadeiros. As janelas reiniciam em cada partição.

## Modelos
- **Original 15%:** regra fixa por perda relativa.
- **Estatístico calibrado:** média de 3 horas do desvio robusto.
- **Isolation Forest:** 160 árvores, até 512 amostras por árvore, ajustado nas observações de treino sem vazamento adicional.
- **Local Outlier Factor (LOF):** 35 vizinhos e modo novidade, ajustado no treino negativo.
- **Random Forest:** 160 árvores, profundidade máxima 12, oito amostras por folha, ponderação balanceada por subamostra, treino com ambas as classes.

Os métodos novos maximizam o F1 na validação; os limiares não são modificados no teste. As etiquetas sintéticas de validação são utilizadas para calibrar os detectores de novidade. As 91 observações de teste incompletas são contabilizadas na cobertura, mas excluídas das métricas por hora.

## Indicadores
Precisão = VP / (VP + FP); revocação = VP / (VP + FN); F1 = média harmônica de precisão e revocação; FPR = FP / (FP + VN). Um evento é detectado se houver pelo menos um alerta durante o seu intervalo. O atraso mediano considera apenas eventos detectados. Comparar detecção por hora e por evento revela duas perspectivas distintas.

## Limitações e referências
A abordagem é um estudo piloto, não um sistema de supervisão hidráulica operacional. A verdade dos vazamentos vem do simulador, e a facilidade de reconhecimento pode mudar em condições reais. O balanço não modela a pressão nas tubulações, e a solução não estima localização exata nem volume de água recuperado.

- Jesus, J. C. V.; Schulis, K. (2017). Monitoramento de redes de distribuição de água para controle de vazamentos. PUCPR.
- Grupo Crise Hídrica (2020). Implantação de sistema de monitoramento e controle hídrico. PUCPR.
- Vrachimis et al. (2022). Battle of the Leakage Detection and Isolation Methods. DOI: [10.1061/(ASCE)WR.1943-5452.0001601](https://doi.org/10.1061/(ASCE)WR.1943-5452.0001601).
- Tornyeviadzi et al. (2023). Semi-supervised anomaly detection methods for leakage identification. DOI: [10.1016/j.mlwa.2023.100501](https://doi.org/10.1016/j.mlwa.2023.100501).
- Karimanzira (2023). Simultaneous Pipe Leak Detection and Localization. DOI: [10.3390/electronics12224665](https://doi.org/10.3390/electronics12224665).

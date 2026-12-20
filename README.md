# HydraControl 2.0

**Detecção de vazamentos em redes de distribuição de água com Ciência de Dados e Machine Learning**

Projeto Integrador da Especialização em Ciência de Dados da UTFPR (2026)

**Autora:** Jessica Caroline Viana de Jesus

> Estudo piloto reproduzível com **dados integralmente sintéticos**. O HydraControl 2.0 não está implantado na rede pública e não utiliza dados operacionais da Sanepar.

**[Acesse o dashboard interativo online](https://jessica-eng-comp.github.io/HydraControl/)** — demonstração pública, sem instalação.

## Sobre o projeto

Vazamentos em tubulações subterrâneas podem permanecer despercebidos e comprometer a eficiência do abastecimento. O HydraControl propõe o monitoramento de setores menores da rede, combinando medições de entrada, saída e consumo dos imóveis. A evolução de 2026 investiga se métodos estatísticos e de aprendizado de máquina podem identificar vazamentos adicionais com maior sensibilidade que a regra original de perda medida acima de 15%.

O desafio é distinguir vazamentos de padrões legítimos de consumo, perdas de fundo e falhas de medição. A solução oferece um pipeline experimental, um notebook de exploração e um dashboard interativo para apoio à interpretação dos resultados.

### Uma pesquisa em evolução

| Ano | Formação | Etapa do projeto |
| --- | --- | --- |
| 2017 | Engenharia de Computação · PUCPR | Arquitetura de telemetria hídrica e regra de balanço de volumes, em coautoria com Karoline Schulis. |
| 2020 | Gestão de Projetos · PUCPR | Planejamento de implantação em maior escala, em trabalho coletivo do Grupo Crise Hídrica. |
| 2026 | Ciência de Dados · UTFPR | Reimplementação das equações documentadas, simulação e comparação experimental de cinco métodos. |

### Arquitetura proposta

```mermaid
flowchart TD
    A["Medidor de entrada"] --> R["Rede do setor"]
    R --> B["Medidor de saída"]
    R --> H["Hidrômetros dos imóveis"]
    A -. leituras .-> C["Concentrador"]
    B -. leituras .-> C
    H -. leituras .-> C
    C --> D["Servidor e banco de dados"]
    D --> E["Balanço hídrico e detecção"]
    E --> F["Dashboard e alertas"]
    F --> G["Operador e inspeção"]
```

Nesta etapa, as medições são geradas por simulação computacional. A proposta física e a atuação hidráulica não fazem parte da implementação atual. Os alertas indicam suspeitas de vazamento no setor, não confirmam a causa ou a localização exata.

## Método e base experimental

- 40.320 registros horários, oito setores hipotéticos, 210 dias de simulação.
- Cenários: normalidade, perdas de fundo, vazamentos pequenos, moderados, grandes e progressivos, picos de demanda, ruído e erro de sensor.
- Engenharia de atributos com resíduo hídrico, perda relativa, perfil histórico por setor e hora e médias móveis retrospectivas.
- Separação cronológica: 120 dias de treino, 30 dias de validação e 60 dias de teste.
- Os quatro métodos novos têm limiares calibrados na validação e congelados no teste. Leituras incompletas ficam sem classificação.

A metodologia e o dicionário de dados estão em [docs/metodologia.md](docs/metodologia.md) e [docs/dados.md](docs/dados.md).

## Resultados no teste independente

A avaliação considera **11.429 registros válidos de 11.520 observações** de teste e 96 eventos simulados.

| Método | Precisão | Revocação | F1 | Falsos positivos | Eventos detectados |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regra original (15%) | 0,875 | 0,400 | 0,549 | **78** | 81/96 |
| Estatístico calibrado | 0,674 | 0,674 | 0,674 | 445 | 87/96 |
| Isolation Forest | 0,509 | 0,673 | 0,579 | 886 | 90/96 |
| Local Outlier Factor | 0,390 | 0,470 | 0,426 | 1.003 | 90/96 |
| Random Forest | 0,716 | **0,693** | **0,704** | 374 | **90/96** |

![Gráfico de precisão, revocação e F1 dos cinco métodos](resultados/comparacao.png)

No experimento, o Random Forest obteve o maior F1, com revocação de 69,3% contra 40% da referência. Nos vazamentos pequenos, a revocação aumentou de 11,2% para 44,1%. A regra original, entretanto, teve substancialmente menos falsos alertas. Não existe um único método ideal para todos os custos operacionais.

![Taxas de alerta por cenário simulado](resultados/cenarios.png)

Os resultados podem ser conferidos em [metricas.csv](resultados/metricas.csv), [metricas_cenario.csv](resultados/metricas_cenario.csv) e [eventos.csv](resultados/eventos.csv).

## Dashboard

O painel está disponível publicamente em [GitHub Pages](https://jessica-eng-comp.github.io/HydraControl/). O código-fonte está em [dashboard/](dashboard/). Ele explora as predições do teste, com filtros de setor, período e algoritmo, indicadores, gráficos, matriz de confusão, registro de alertas e exportação CSV.

Para executar localmente, abra um terminal na pasta do repositório:

```bash
python -m http.server 8000 --directory dashboard
```

Em seguida, acesse [http://localhost:8000](http://localhost:8000). Os dados já estão incorporados no arquivo `dashboard/dados.js`; não há necessidade de treinar os modelos para visualizar o painel.

## Reproduzir o experimento

Ambiente de referência: Python 3.12. As bibliotecas e respectivas versões estão em [requirements.txt](requirements.txt). Os CSVs e gráficos experimentais estão incluídos para facilitar a inspeção e são inteiramente sintéticos.

```bash
python -m venv .venv
```

Ative o ambiente virtual:

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Linux/macOS: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python experimento.py
python testar.py
python scripts/gerar_dashboard.py
python scripts/gerar_dashboard.py --check
```

O script experimental gera os arquivos em `dados/` e `resultados/`. A semente aleatória fixa e as versões registradas em `resultados/configuracao.json` permitem reproduzir o estudo. Para explorar em Jupyter, instale separadamente `jupyterlab` e abra [HydraControl.ipynb](HydraControl.ipynb) na pasta raiz.

## Organização

```text
hydracontrol-2.0/
├── experimento.py            # Simulação, atributos, treinamento e avaliação
├── testar.py                  # Verificações automatizadas do experimento
├── HydraControl.ipynb         # Notebook de análise
├── requirements.txt           # Dependências fixadas
├── dados/                     # Telemetria sintética
├── resultados/                # Métricas, predições, eventos e gráficos
├── dashboard/                 # Painel local em HTML, CSS e JavaScript
├── scripts/gerar_dashboard.py # Geração dos dados do painel a partir dos CSVs
├── docs/                      # Metodologia e dicionário de dados
├── .github/workflows/         # Validação automatizada
└── CITATION.cff               # Metadados de citação
```

## Limitações e próximos passos

A base foi construída por balanço físico simplificado, sem modelar as equações hidráulicas de pressão e escoamento. A maior F1 na simulação não implica generalização para redes reais nem redução efetiva de desperdício. Próximas etapas: avaliar em benchmarks independentes e telemetria de campo, incorporar pressão e qualidade dos sensores e calibrar o custo dos falsos positivos.

## Créditos

**Jessica Caroline Viana de Jesus** — Projeto Integrador de Ciência de Dados, UTFPR, 2026.

Pesquisa de origem: Jessica Caroline Viana de Jesus e Karoline Schulis (PUCPR, 2017). Desenvolvimento do planejamento de implantação: Grupo Crise Hídrica (PUCPR, 2020).

Referências técnicas em [docs/metodologia.md](docs/metodologia.md). Os documentos acadêmicos anteriores, artigo para avaliação e roteiro de vídeo não fazem parte desta edição de portfólio.

A licença para reutilização ainda não foi definida pela autora.

"""Converte os artefatos do teste em um arquivo JS estático para o dashboard."""
from pathlib import Path
import argparse
import json
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
RESULTADOS = ROOT / "resultados"
TARGET = ROOT / "dashboard" / "dados.js"
MODELOS = ["Original 15%", "Estatístico calibrado", "Isolation Forest", "LOF", "Random Forest"]
COLUNAS = ["timestamp", "setor", "entrada_m3", "saida_m3", "consumo_m3",
           "residuo_m3", "perda_relativa", "cenario", "evento_id",
           "vazamento", "valido"] + ["alerta_" + m for m in MODELOS]
def ler(path):
    return pd.read_csv(RESULTADOS / path)
def organizar():
    df = ler("predicoes_teste.csv")[COLUNAS].copy()
    df["timestamp"] = df["timestamp"].str.slice(0, 16)
    for c in COLUNAS[2:7]:
        df[c] = df[c].round(5)
    # Usa None (JSON null) para leituras incompletas, sem inventar valores.
    rows = df.astype(object).where(pd.notna(df), None).values.tolist()
    return {
        "models": MODELOS, "columns": COLUNAS, "rows": rows,
        "metrics": ler("metricas.csv").to_dict(orient="records"),
        "scenarios": ler("metricas_cenario.csv").to_dict(orient="records"),
        "partitions": ler("particoes.csv").to_dict(orient="records"),
    }
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="Verifica dados do painel sem alterar o arquivo")
    args = p.parse_args()
    novo = organizar()
    if args.check:
        antigo = json.loads(TARGET.read_text(encoding="utf-8").strip().removeprefix("window.HYDRA_DATA=").removesuffix(";"))
        if antigo != novo:
            raise SystemExit("O dashboard diverge dos CSVs; execute o script novamente.")
        print("OK: dados do dashboard conferem com os resultados.")
        return
    TARGET.write_text("window.HYDRA_DATA=" + json.dumps(novo, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + ";\n", encoding="utf-8")
    print(f"Dashboard atualizado: {len(novo['rows']):,} observações.")
if __name__ == "__main__":
    main()

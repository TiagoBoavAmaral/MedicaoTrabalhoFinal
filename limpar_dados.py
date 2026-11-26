"""
Script de limpeza e tratamento dos dados do survey
"Assistentes de IA e Maturidade Profissional"
Disciplina: Medição e Experimentação em Eng. de Software
"""

import csv
import math
from collections import defaultdict

# ─── Caminhos ───────────────────────────────────────────────────────────────
INPUT_FILE  = r"c:\Users\fofam\OneDrive\Documentos\Faculdade\MedicaoTrabalhoFinal\Assistentes de IA e maturidade profissional.csv"
OUTPUT_FILE = r"c:\Users\fofam\OneDrive\Documentos\Faculdade\MedicaoTrabalhoFinal\dados_tratados.csv"
LOG_FILE    = r"c:\Users\fofam\OneDrive\Documentos\Faculdade\MedicaoTrabalhoFinal\log_descartes.txt"

# ─── Mapeamentos Likert ─────────────────────────────────────────────────────
LIKERT_CONCORDANCIA = {
    "1 – Discordo totalmente":    1,
    "2 – Discordo parcialmente":  2,
    "3 – Nem concordo nem discordo": 3,
    "4 – Concordo parcialmente":  4,
    "5 – Concordo totalmente":    5,
}

LIKERT_FREQUENCIA = {
    "1 – Nunca":        1,
    "2 – Raramente":    2,
    "3 – Às vezes":     3,
    "4 – Frequentemente": 4,
    "5 – Sempre":       5,
}

def parse_likert(value):
    value = value.strip()
    if value in LIKERT_CONCORDANCIA:
        return LIKERT_CONCORDANCIA[value]
    if value in LIKERT_FREQUENCIA:
        return LIKERT_FREQUENCIA[value]
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

def parse_experiencia(value):
    value = value.strip().replace(",", ".")
    try:
        return float(value)
    except (ValueError, TypeError):
        return None

# ─── Leitura ─────────────────────────────────────────────────────────────────
with open(INPUT_FILE, encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

total_bruto = len(rows)

# ─── Renomear colunas para nomes curtos ──────────────────────────────────────
COL_TIMESTAMP      = "Carimbo de data/hora"
COL_CONSENTIMENTO  = "Você concorda em participar?"
COL_MAIOR18        = "Você tem 18 anos ou mais?"
COL_PROFISSIONAL   = "Você atua profissionalmente no Brasil em atividades de programação, inclusive em estágio?"
COL_TURMA          = "Você pertence à turma de Medição e Experimentação em que este trabalho será entregue?"
COL_USOU_IA        = "Nos últimos 30 dias, você usou um assistente de IA no trabalho para obter sugestões de código que pôde avaliar?"
COL_EXPERIENCIA    = "Há quantos anos você atua profissionalmente em desenvolvimento de software? Inclua estágios com programação e use decimais para frações de ano. Use ponto (.) como separador decimal (ex.: 0.5 = 6 meses)."
COL_PROD1          = "Com o assistente de IA, concluí tarefas de programação em menos tempo."
COL_PROD2          = "Com o assistente de IA, consegui concluir mais tarefas no mesmo tempo."
COL_PROD3          = "Com o assistente de IA, precisei de menos esforço para concluir tarefas de programação."
COL_VER1           = "Li e revisei o código sugerido antes de decidir se o usaria."
COL_VER2           = "Testei o comportamento do código sugerido antes de decidir se o usaria."
COL_VER3           = "Conferi se a sugestão respeitava os requisitos da tarefa antes de decidir se a usaria."
COL_ATENCAO        = "Para confirmar a leitura desta pergunta, selecione \u201cConcordo parcialmente\u201d."
COL_ABERTA         = "Descreva uma situação em que o uso ou a verificação de uma sugestão de IA afetou seu trabalho. Evite nomes, trechos de código e informações internas."

# ─── Critérios de descarte ───────────────────────────────────────────────────
descartes = []
validos   = []

for i, row in enumerate(rows, start=2):  # linha 2 = primeira linha de dados
    motivo = None

    if row.get(COL_CONSENTIMENTO, "").strip() != "Sim":
        motivo = "Não deu consentimento"
    elif row.get(COL_MAIOR18, "").strip() != "Sim":
        motivo = "Menor de 18 anos"
    elif row.get(COL_PROFISSIONAL, "").strip() != "Sim":
        motivo = "Não atua profissionalmente em programação"
    elif row.get(COL_TURMA, "").strip() == "Sim":
        motivo = "Pertence à turma (excluído por protocolo)"
    elif row.get(COL_USOU_IA, "").strip() != "Sim":
        motivo = "Não usou assistente de IA no trabalho nos últimos 30 dias"
    elif row.get(COL_ATENCAO, "").strip() != "4 – Concordo parcialmente":
        motivo = f"Falhou na pergunta de atenção (respondeu: '{row.get(COL_ATENCAO,'').strip()}')"

    if motivo:
        descartes.append({"linha_csv": i, "timestamp": row.get(COL_TIMESTAMP, ""), "motivo": motivo})
    else:
        validos.append(row)

# ─── Construir CSV tratado ───────────────────────────────────────────────────
treated_rows = []
for row in validos:
    exp = parse_experiencia(row.get(COL_EXPERIENCIA, ""))
    prod1 = parse_likert(row.get(COL_PROD1, ""))
    prod2 = parse_likert(row.get(COL_PROD2, ""))
    prod3 = parse_likert(row.get(COL_PROD3, ""))
    ver1  = parse_likert(row.get(COL_VER1, ""))
    ver2  = parse_likert(row.get(COL_VER2, ""))
    ver3  = parse_likert(row.get(COL_VER3, ""))

    # Scores compostos (média dos itens do construto)
    prod_items = [x for x in [prod1, prod2, prod3] if x is not None]
    ver_items  = [x for x in [ver1,  ver2,  ver3 ] if x is not None]
    score_produtividade = round(sum(prod_items) / len(prod_items), 4) if prod_items else None
    score_verificacao   = round(sum(ver_items)  / len(ver_items),  4) if ver_items  else None

    # Grupo de experiência (para filtros no dashboard)
    if exp is not None:
        if exp < 1:
            grupo_exp = "< 1 ano"
        elif exp < 3:
            grupo_exp = "1 a 3 anos"
        elif exp < 6:
            grupo_exp = "3 a 6 anos"
        else:
            grupo_exp = "> 6 anos"
    else:
        grupo_exp = None

    treated_rows.append({
        "timestamp":           row.get(COL_TIMESTAMP, ""),
        "experiencia_anos":    exp,
        "grupo_experiencia":   grupo_exp,
        "prod1_tempo":         prod1,
        "prod2_volume":        prod2,
        "prod3_esforco":       prod3,
        "score_produtividade": score_produtividade,
        "ver1_leitura":        ver1,
        "ver2_teste":          ver2,
        "ver3_requisitos":     ver3,
        "score_verificacao":   score_verificacao,
        "resposta_aberta":     row.get(COL_ABERTA, "").strip(),
    })

# ─── Salvar CSV tratado ──────────────────────────────────────────────────────
fieldnames = [
    "timestamp", "experiencia_anos", "grupo_experiencia",
    "prod1_tempo", "prod2_volume", "prod3_esforco", "score_produtividade",
    "ver1_leitura", "ver2_teste", "ver3_requisitos", "score_verificacao",
    "resposta_aberta",
]

with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(treated_rows)

# ─── Alfa de Cronbach ────────────────────────────────────────────────────────
def cronbach_alpha(matrix):
    """matrix: lista de listas (cada linha = um respondente, cada coluna = um item)"""
    n_items = len(matrix[0])
    n_resp  = len(matrix)
    if n_resp < 2 or n_items < 2:
        return None
    # Variância de cada item
    means   = [sum(col) / n_resp for col in zip(*matrix)]
    var_items = []
    for j in range(n_items):
        col_j = [matrix[i][j] for i in range(n_resp)]
        var_j = sum((x - means[j]) ** 2 for x in col_j) / (n_resp - 1)
        var_items.append(var_j)
    # Variância dos escores totais
    totals = [sum(matrix[i]) for i in range(n_resp)]
    mean_total = sum(totals) / n_resp
    var_total  = sum((t - mean_total) ** 2 for t in totals) / (n_resp - 1)
    alpha = (n_items / (n_items - 1)) * (1 - sum(var_items) / var_total)
    return round(alpha, 4)

prod_matrix = [[r["prod1_tempo"], r["prod2_volume"], r["prod3_esforco"]]
               for r in treated_rows if all(r[k] is not None for k in ["prod1_tempo","prod2_volume","prod3_esforco"])]
ver_matrix  = [[r["ver1_leitura"], r["ver2_teste"], r["ver3_requisitos"]]
               for r in treated_rows if all(r[k] is not None for k in ["ver1_leitura","ver2_teste","ver3_requisitos"])]

alpha_prod = cronbach_alpha(prod_matrix)
alpha_ver  = cronbach_alpha(ver_matrix)

# ─── Correlação de Spearman (experiência × produtividade e experiência × verificação) ──
def spearman_corr(x, y):
    """Correlação de Spearman entre listas x e y"""
    n = len(x)
    if n < 3:
        return None, None
    def rank(lst):
        sorted_vals = sorted(enumerate(lst), key=lambda t: t[1])
        ranks = [0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and sorted_vals[j+1][1] == sorted_vals[i][1]:
                j += 1
            avg_rank = (i + j) / 2 + 1
            for k in range(i, j + 1):
                ranks[sorted_vals[k][0]] = avg_rank
            i = j + 1
        return ranks
    rx, ry = rank(x), rank(y)
    mean_rx = sum(rx) / n
    mean_ry = sum(ry) / n
    num   = sum((rx[i] - mean_rx) * (ry[i] - mean_ry) for i in range(n))
    den_x = math.sqrt(sum((rx[i] - mean_rx) ** 2 for i in range(n)))
    den_y = math.sqrt(sum((ry[i] - mean_ry) ** 2 for i in range(n)))
    if den_x == 0 or den_y == 0:
        return None, None
    rho = num / (den_x * den_y)
    # p-valor aproximado via estatística t
    t_stat = rho * math.sqrt((n - 2) / (1 - rho ** 2)) if abs(rho) < 1 else float("inf")
    return round(rho, 4), round(t_stat, 4)

pairs_exp_prod = [(r["experiencia_anos"], r["score_produtividade"])
                  for r in treated_rows if r["experiencia_anos"] is not None and r["score_produtividade"] is not None]
pairs_exp_ver  = [(r["experiencia_anos"], r["score_verificacao"])
                  for r in treated_rows if r["experiencia_anos"] is not None and r["score_verificacao"] is not None]

rho_prod, t_prod = spearman_corr([p[0] for p in pairs_exp_prod], [p[1] for p in pairs_exp_prod])
rho_ver,  t_ver  = spearman_corr([p[0] for p in pairs_exp_ver],  [p[1] for p in pairs_exp_ver])

# ─── Margem de erro (proporção, 95%) ─────────────────────────────────────────
n_valid = len(treated_rows)
margem_erro = round(1.96 * math.sqrt(0.25 / n_valid) * 100, 1) if n_valid > 0 else None

# ─── Estatísticas descritivas dos scores ─────────────────────────────────────
def desc_stats(values):
    values = [v for v in values if v is not None]
    n = len(values)
    if n == 0:
        return {}
    mean  = sum(values) / n
    sorted_v = sorted(values)
    median = sorted_v[n // 2] if n % 2 == 1 else (sorted_v[n // 2 - 1] + sorted_v[n // 2]) / 2
    var   = sum((v - mean) ** 2 for v in values) / (n - 1) if n > 1 else 0
    std   = math.sqrt(var)
    return {"n": n, "mean": round(mean, 3), "median": round(median, 3),
            "std": round(std, 3), "min": min(values), "max": max(values)}

stats_prod = desc_stats([r["score_produtividade"] for r in treated_rows])
stats_ver  = desc_stats([r["score_verificacao"]   for r in treated_rows])
stats_exp  = desc_stats([r["experiencia_anos"]    for r in treated_rows])

# ─── Distribuição dos grupos de experiência ───────────────────────────────────
grupos = defaultdict(int)
for r in treated_rows:
    grupos[r["grupo_experiencia"]] += 1

# ─── Log de descartes + resumo estatístico ──────────────────────────────────
with open(LOG_FILE, "w", encoding="utf-8") as f:
    f.write("=" * 60 + "\n")
    f.write("RELATÓRIO DE LIMPEZA DE DADOS\n")
    f.write("Survey: Assistentes de IA e Maturidade Profissional\n")
    f.write("=" * 60 + "\n\n")

    f.write(f"Total bruto de respostas:  {total_bruto}\n")
    f.write(f"Total de descartes:        {len(descartes)}\n")
    f.write(f"Total de respostas válidas:{n_valid}\n\n")

    f.write("-" * 60 + "\n")
    f.write("DESCARTES DETALHADOS\n")
    f.write("-" * 60 + "\n")
    for d in descartes:
        f.write(f"  Linha {d['linha_csv']:>3} | {d['timestamp']} | {d['motivo']}\n")

    f.write("\n" + "-" * 60 + "\n")
    f.write("CONFIABILIDADE DOS CONSTRUTOS (Alfa de Cronbach)\n")
    f.write("-" * 60 + "\n")
    f.write(f"  Produtividade Percebida (3 itens): α = {alpha_prod}\n")
    f.write(f"  Comportamento de Verificação (3 itens): α = {alpha_ver}\n\n")

    f.write("-" * 60 + "\n")
    f.write("CORRELAÇÃO DE SPEARMAN (Experiência × Construtos)\n")
    f.write("-" * 60 + "\n")
    f.write(f"  Experiência × Produtividade: ρ = {rho_prod}  (t = {t_prod}, n = {len(pairs_exp_prod)})\n")
    f.write(f"  Experiência × Verificação:   ρ = {rho_ver}   (t = {t_ver},  n = {len(pairs_exp_ver)})\n\n")

    f.write("-" * 60 + "\n")
    f.write("MARGEM DE ERRO (proporção, 95%, p=0,5)\n")
    f.write("-" * 60 + "\n")
    f.write(f"  n = {n_valid}  →  margem ≈ ±{margem_erro} p.p.\n\n")

    f.write("-" * 60 + "\n")
    f.write("ESTATÍSTICAS DESCRITIVAS\n")
    f.write("-" * 60 + "\n")
    f.write(f"  Score Produtividade: {stats_prod}\n")
    f.write(f"  Score Verificação:   {stats_ver}\n")
    f.write(f"  Experiência (anos):  {stats_exp}\n\n")

    f.write("-" * 60 + "\n")
    f.write("DISTRIBUIÇÃO POR GRUPO DE EXPERIÊNCIA\n")
    f.write("-" * 60 + "\n")
    order = ["< 1 ano", "1 a 3 anos", "3 a 6 anos", "> 6 anos"]
    for g in order:
        f.write(f"  {g}: {grupos.get(g, 0)} respondentes\n")

# ─── Resumo no console ───────────────────────────────────────────────────────
print("=" * 60)
print("RESUMO DA LIMPEZA")
print("=" * 60)
print(f"  Respostas brutas:   {total_bruto}")
print(f"  Descartes:          {len(descartes)}")
print(f"  Respostas válidas:  {n_valid}")
print()
print("DESCARTES:")
for d in descartes:
    print(f"  Linha {d['linha_csv']:>3} | {d['motivo']}")
print()
print(f"Alfa de Cronbach — Produtividade: {alpha_prod}")
print(f"Alfa de Cronbach — Verificação:   {alpha_ver}")
print()
print(f"Spearman Exp×Produtividade: ρ={rho_prod}  t={t_prod}")
print(f"Spearman Exp×Verificação:   ρ={rho_ver}   t={t_ver}")
print()
print(f"Margem de erro (n={n_valid}): ±{margem_erro} p.p.")
print()
print(f"CSV tratado salvo em: {OUTPUT_FILE}")
print(f"Log salvo em:         {LOG_FILE}")

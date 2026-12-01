# Assistentes de IA e Maturidade Profissional no Desenvolvimento de Software

**Disciplina:** Medição e Experimentação em Engenharia de Software (PUC Minas · 2º/2026)  

**Integrantes:**
- João Victor Filardi Souza Pinto
- Kayque Allan Ribeiro Freitas
- Leonardo de Freitas Viana
- Tiago Boaventura Amaral

**Link do Formulário:** https://forms.gle/G4aoseXLwAfixHpj6

**Link do Dashboard:** https://medicaotrabalhofinal.streamlit.app/

---

## Sobre o projeto

Este repositório contém os artefatos da **Parte 1 (Planejamento)** e **Parte 2 (Dashboard e Análise)** de um survey pré-registrado sobre a associação entre tempo de experiência profissional, produtividade percebida e práticas de verificação de código gerado por assistentes de IA.

O dashboard (`dashboard.py`) lê diretamente os dados brutos coletados no formulário, aplica os critérios de limpeza definidos no protocolo pré-registrado e gera todas as métricas, gráficos e testes estatísticos em tempo real.

---

## Estrutura dos arquivos

| Arquivo | Descrição |
|---|---|
| `dashboard.py` | Dashboard interativo em Streamlit (lê diretamente o CSV bruto) |
| `Assistentes de IA e maturidade profissional.csv` | Exportação bruta das respostas coletadas (`70` registros) |
| `limpar_dados.py` | Script auxiliar de limpeza e resumo estatístico |
| `dados_tratados.csv` | Base tratada gerada pelo `limpar_dados.py` (`54` registros válidos) |
| `log_descartes.txt` | Relatório detalhado dos descartes e métricas iniciais |
| `Planejamento_IAeMaturidadeProfissional.pdf` | Protocolo pré-registrado entregue na Parte 1 |
| `enunciado_trabalho_final.md` | Enunciado oficial do trabalho |

---

## Como rodar o dashboard

### 1. Pré-requisitos
- **Python 3.10+** instalado

### 2. Instalar as dependências
No terminal, dentro da pasta do projeto, execute:

```bash
pip install streamlit pandas plotly scipy numpy statsmodels
```

### 3. Executar o Streamlit
```bash
streamlit run dashboard.py
```

O navegador abrirá automaticamente (geralmente em `http://localhost:8501`).

---

## O que o dashboard apresenta

- **Barra lateral:** filtros descritivos por faixa de experiência (`< 2 anos`, `2 a < 5 anos`, `≥ 5 anos`) e intervalo exato em anos.
- **👥 Perfil da Amostra:** total recebido (`70`), descartados (`16`) com motivos na ordem do protocolo, válidos (`54`), margem nominal (`±13,3 pp`), resumo por mediana/IQR e volume diário de coleta.
- **📊 Itens Likert:** gráficos de barras divergentes alinhados no ponto neutro para Produtividade (`P1–P3`) e Verificação (`V1–V3`), além dos boxplots dos escores compostos por faixa de experiência.
- **🔬 Questões de Pesquisa (RQ1 e RQ2):** análise principal sobre a amostra válida completa (`n = 54`) com correlação de Spearman bilateral, correção de Holm, IC 95% por bootstrap (`5.000` reamostragens) e proporções com média ≥ 4.
- **🧮 Confiabilidade e Aberta (Q1):** Alfa de Cronbach, mapas de calor de correlação inter-item e categorização agregada das `27` respostas abertas válidas.
- **📋 Metodologia e Desvios:** objetivo GQM, comparação planejado × executado, ameaças à validade e rastreabilidade completa do questionário.
- **📄 Dados Brutos:** visualização tabular do CSV bruto coletado.

---

## Ética e LGPD

- O formulário não coletou nome, e-mail ou login.
- Nas abas de apresentação, textos livres individuais da pergunta aberta (`Q1`) e horários individuais de envio são omitidos para preservar o anonimato dos participantes.

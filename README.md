# Cosmopeia Codex

Corpus do SUS, com recorte inicial em saúde digital e objetivo de compor um Vade Mecum do SUS. Segue a organização do [Cosmopeia PES](https://github.com/LabXiabr/cosmopeia_pes).

## Diagnóstico e piloto da CIT

Na raiz do clone, com Python 3.9+ e pdftotext, sem instalação de pacotes Python, execute

```bash
python3 -m unittest discover -s tests -v
python3 scripts/codex.py --cit
```

Sem --cit, apenas o diagnóstico local é executado. A raiz de trabalho padrão é ~/.local/share/cosmopeia_codex, configurável com CODEX_DATA. Use diretório privado fora do Git e da árvore servida pela web. Não use sudo.

O inventário local verifica volumes, caminhos reais, permissões aparentes, espaço livre e diretórios relacionados até dois níveis. Não cria estruturas nos volumes examinados. Consulte inventario.json localmente. O diagnóstico não determina quais caminhos o servidor web expõe.

O piloto consulta o [índice oficial de fevereiro de 2024](https://www.gov.br/saude/pt-br/acesso-a-informacao/gestao-do-sus/articulacao-interfederativa/cit/pautas-de-reunioes-e-resumos/2024/fevereiro). Seleciona links de pauta, resumo e ata pelo início do endereço do documento. Mudanças no portal ou títulos fora do padrão podem gerar lacunas. Preserva HTML e PDFs por SHA-256 em raw, registra cada execução em runs e extrai texto por página em bronze. Os marcadores são exploratórios. Não há OCR.

Código de saída 2 indica revisão, inclusive se faltar pauta ou resumo, houver falha ou página sem texto. Confira o manifesto local. A ata é opcional e permanece distinta do resumo. O sucesso indica cobertura técnica mínima, sem validar o mérito dos documentos.

## Retorno pelo GitHub

Revise e envie apenas o resumo agregado, inclusive se houver falha de coleta.

```bash
cat reports/latest/qc.json
git add -- reports/latest/qc.json
git diff --cached -- reports/latest/qc.json
git commit -m "Registra controle de qualidade do piloto CIT" -- reports/latest/qc.json
git push -u origin main
```

Se o relatório estiver idêntico, não é necessário novo commit. O repositório não publica automaticamente documentos ou dados em servidor. Veja o [contrato inicial](docs/contrato.md).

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

## Coleta histórica da CIT

Execute a partir da raiz do clone. Defina CODEX_DATA como o caminho absoluto de um diretório de processamento existente, fora da publicação web e do Git. Mantenha a pasta pública separada. Use Python 3.9+ em Linux com pdftotext.

```bash
python3 -m unittest discover -s tests -v
python3 -m scripts.cit 2024 2025 2026
cat reports/latest/cit.json
```

A coleta consulta os índices anuais e mensais oficiais com intervalo mínimo de um segundo, em ordem decrescente de ano. Cada PDF concluído deixa um checkpoint. Repita o mesmo comando para retomar. A verificação de SHA-256 local evita repetir downloads concluídos. Use --atualizar para conferir republicações nas mesmas URLs. O piloto anterior é independente.

Sob CODEX_DATA/cit ficam raw, bronze, checkpoint e runs. Cada execução preserva seu manifesto local por ano. O resumo reports/latest/cit.json contém a última coleta concluída de cada ano disponível na raiz local e é regravado ao fechar cada ano. Contagens de documentos são por hash distinto dentro do ano de catálogo. O mês do índice pode diferir da data efetiva da reunião.

O estado revisar (saída 2) indica erro, página sem texto, links não classificados ou cobertura que precisa de conferência. Examine o manifesto local. Os links são selecionados pelos nomes nas URLs, sem varrer paginação ou formatos legados arbitrários. A ausência de um par mensal pode refletir o próprio calendário da CIT. O estado coletado não comprova completude, pactuação ou publicação. A pasta pública permanece intocada.

Após revisão, envie somente o QC agregado.

```bash
git add -- reports/latest/cit.json
git diff --cached -- reports/latest/cit.json
git commit -m "Registra cobertura histórica da CIT" -- reports/latest/cit.json
git push
```

## Conferência por reunião

Com a mesma variável CODEX_DATA, execute python3 -m scripts.cit_qc após a coleta. A rotina trabalha offline sobre o último manifesto anual concluído. O arquivo reconciliacao.json ao lado do manifesto contém URLs, evidências de identificação e hashes dos documentos. Apenas reports/latest/cit_reunioes.json pode seguir para o Git com os agregados dessa etapa.

Chave provisória de agrupamento por ano do índice, natureza ordinária ou extraordinária e número da reunião. O algoritmo compara título, URL e os primeiros 450 caracteres da primeira página. Identificações divergentes ou ausentes ficam fora dos pares. Pares representam pauta e pelo menos um resumo ou ata. Sem registro significa que o conjunto identificado não contém resumo nem ata para a pauta. Múltiplos conta reuniões com mais de um documento distinto da mesma espécie. A conferência não prova que os documentos foram publicados em uma data específica ou que houve pactuação.

Os links anteriormente sem classificação recebem rótulos preliminares de apoio, candidato a documento ou outro. A análise não baixa novos arquivos. A ausência de documentos no recorte depende da cobertura dos índices, da classificação e da extração. Verifique o manifesto antes de concluir ausência de publicação.

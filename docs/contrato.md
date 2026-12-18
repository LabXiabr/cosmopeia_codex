# Contrato inicial

A raiz pública proposta é https://dados.labx.ia.br/codex/ e depende de validação do mapeamento local. Minutas ficam no Drive. Documentos públicos devem ter registro no Drive e no catálogo aberto, com íntegra no servidor quando autorizada. O Git recebe código, vocabulários, decisões públicas e QC agregado. O diagnóstico local é privado.

## Identidade e camadas

Separar identidade do documento, versão textual e captura binária. O nome de exibição segue NN.FF FAMILIA - DATA - AUTORIDADE TIPO NUMERO - Assunto. Usar a precisão de data disponível. Ver catalog/familias.tsv. A família reúne PNIIS e PNISD sem inferir substituição jurídica.

Raw preserva a fonte. Bronze registra texto, página e marcadores. Silver deverá estruturar reunião, item, evidência, decisão, ato e dispositivo. Gold deverá relacionar pactuações e publicações. Parquet e DuckDB entram após a validação da extração.

## Critérios para a CIT

Guardar separadamente data da reunião, disponibilização de pauta, ata ou resumo, assinatura, publicação no DOU e vigência. Registrar URL, hash, página e trecho de cada evidência. Em 29/02/2024, revisar o item 2.2 sobre vacinação na RNDS e o 3.1 sobre maturidade digital. A seção da pauta indica intenção. Exigir encaminhamento explícito para confirmar pactuação.

Permitir vários atos por pactuação e várias pactuações por ato. Identificar diferenças de objeto, prazo, financiamento e responsabilidades, com revisão humana. Calcular dias até a publicação a partir da reunião com decisão confirmada. Em relações múltiplas, distinguir primeira publicação e cobertura integral. Registrar data de corte e fontes pesquisadas para atos ainda não localizados. Restringir o denominador às decisões que demandem ato.

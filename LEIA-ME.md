# MIS | Atualização CMAHub

## Antes de publicar

O pacote contém a base real completa. Mantenha a pasta inteira sob controle de acesso. No GitHub Pages público, qualquer pessoa pode baixar o arquivo dados/CMAHub.csv e consultar o endereço de e-mail do aprovador. O fluxo de aprovação organiza o envio manual e não protege o CSV de origem. Se o acesso à base precisar depender de autorização, não publique a pasta em site público. Use hospedagem restrita e um serviço autenticado no servidor para limitar as consultas e exportações.

## Instalação

1. Extraia o ZIP. Guarde Aprovar.html fora da pasta publicada.
2. Para testar localmente, abra o terminal dentro de site e execute com Python 3 instalado
   `py -m http.server 8080 --bind 127.0.0.1`
   Acesse http://127.0.0.1:8080/ e encerre com Ctrl+C. Abrir index.html diretamente pode bloquear a leitura da base.
3. Se a divulgação estiver autorizada, substitua os arquivos da raiz publicada pelo CONTEÚDO de site. Mantenha index.html, config.js, styles.css e app.js juntos e a subpasta dados/CMAHub.csv com as mesmas maiúsculas. Não mantenha cópias antigas da base na área pública. O histórico do Git também pode conter arquivos antigos.
4. Confirme a publicação e recarregue com Ctrl+F5. Se aparecer HTTP 404, confirme o caminho e a grafia de dados/CMAHub.csv na versão publicada.
5. Para atualizar, substitua a base mantendo o caminho, edite config.js e publique novamente. O título controla o cabeçalho principal. As horas planejadas estão em branco. Preencha horasTotais com a soma das horas de todas as máquinas do período integral para calcular MTBF e disponibilidade. Esses indicadores não são recalculados por categoria ou time. Os registros incluem todos os times por padrão.

## Solicitação e aprovação

1. Na aba Quebras, filtre e clique em Solicitar exportação CSV. Informe nome, e-mail, empresa ou setor e finalidade. Clique em Preparar e-mail, abra o Gmail e envie. Também é possível copiar o texto para outro cliente de e-mail.
2. O responsável confere o remetente real, a finalidade e a permissão do solicitante. O formulário contém declarações do visitante. O código MIS3- identifica apenas o recorte.
3. Abra Aprovar.html por duplo clique no computador. Escolha a mesma versão de site/dados/CMAHub.csv usada pelo solicitante, cole apenas o código completo iniciado por MIS3- e clique em Conferir recorte. A quantidade é conferida, mas bases diferentes podem ter a mesma contagem.
4. Revise o período e todos os filtros. Para autorizar, clique em Aprovar e gerar CSV, confirme e anexe o arquivo gerado à resposta no Gmail. Para negar, responda sem anexo. Não há disparo automático nem armazenamento de senha.

## Validação da base

5.822 registros de 07/01 a 23/12/2026, 241.566 minutos. A base original foi preservada. Há 105 términos com data inicial repetida e hora menor. A validação aceita a virada de dia quando o intervalo corresponde à coluna Tempo (min). As datas originais continuam visíveis. Categoria vazia aparece como Sem categoria, operação vazia como Sem operação. O arquivo gerado usa os rótulos do painel, UTF-8 e ponto e vírgula.

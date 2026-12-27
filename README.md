# MIS público | GitHub Pages

Abra index.html no navegador para consultar a versão pronta. Para publicar, envie apenas index.html à raiz da branch main do repositório MIS. Todos os dados incorporados podem ser copiados, inclusive os valores do HDE.

## Atualização local
1. Substitua dados/CMAHub.csv e dados/HDE.csv mantendo os nomes, os cabeçalhos e o separador ponto e vírgula. Use UTF-8 ou Windows-1252.
2. Abra um terminal na pasta extraída e execute py Gerar_MIS.py (Python 3.10+ sem bibliotecas adicionais).
3. Confira os resultados em index.html antes de substituir o arquivo publicado. As alterações nos CSV só entram no painel após gerar o HTML novamente.

## Edição
- src/modelo.html contém a estrutura e src/styles.css define o tema.
- src/app.js contém filtros, gráficos, cálculos e o destinatário CONFIG.email. Preserve os marcadores entre chaves duplas ao editar. Execute o gerador após as alterações.
- O HDE é mensal e consolidado. Para MTBF e disponibilidade, selecione meses completos sem restringir semana, máquina, turno ou operação. Esses dois indicadores consideram todas as categorias e times.
- Na aba Quebras, o visitante pode preparar uma solicitação e enviá-la pelo Gmail. Para responder, abra Aprovar.html localmente, escolha o mesmo CMAHub.csv e cole o código MIS3- do e-mail. Confira os dados e anexe o arquivo gerado à resposta. A aprovação é manual e não impede cópias da página pública.

Esta edição estática não inclui contas, banco SQLite nem servidor da versão privada.

# MIS | Indicadores de manutenção

Painel estático em português. Não requer banco de dados, npm ou compilação.

## Testar no Windows

Extraia o ZIP. Abra o terminal na pasta que contém index.html e execute com Python 3 instalado.

    py -m http.server 8080 --bind 127.0.0.1

Abra http://127.0.0.1:8080/ e encerre com Ctrl+C. Outra opção é usar Live Server no VS Code em localhost. Abrir index.html com duplo clique pode bloquear o carregamento automático do CSV.

Em localhost, Importar CSV permite conferir uma cópia no navegador. Essa ação não escreve no repositório. A opção Base compartilhada mostra o arquivo servido. A prévia local fica no armazenamento do navegador até ser substituída ou até limpar os dados do site.

## Publicar no GitHub Pages

1. Revise todos os dados antes do primeiro commit. Qualquer pessoa com acesso à página pode obter o CSV completo, incluindo colunas extras. Os filtros não restringem o acesso. Use apenas dados autorizados para divulgação. Para informações internas, use hospedagem com controle de acesso.
2. Envie o conteúdo extraído à raiz do repositório na branch main. Confira se index.html está na raiz e dados/quebras.csv na subpasta dados.
3. Em Settings → Pages → Build and deployment, escolha Deploy from a branch, main e / (root). Salve e aguarde a publicação.
4. Abra o endereço indicado pelo Pages e confira os filtros. O modo externo permite consultar e exportar o recorte, sem gravar mudanças no servidor.
5. Para atualizar, substitua dados/quebras.csv, revise config.js e envie o novo commit. Após a publicação, recarregue a página.

[Documentação do GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## Editar

- index.html contém a estrutura. styles.css controla o tema.
- app.js contém a leitura, filtros, indicadores e gráficos.
- config.js define título, caminho relativo do CSV e horas planejadas totais. Troque as 168 horas fictícias pelo valor real ou null.
- dados/quebras.csv é o modelo das 11 colunas. Mantenha os cabeçalhos. Use UTF-8 ou Windows-1252, separador ponto e vírgula, vírgula ou tabulação, datas DD/MM/AAAA e horas HH:MM. Cada linha representa uma quebra. Semana vem do arquivo. O filtro usa a data de início. Para ocorrências abertas, deixe data e hora de término vazias.

## Conferência dos indicadores

Tempo min prevalece sobre o intervalo dos horários. A soma presume que os tempos de uma mesma máquina não se sobrepõem. MTTR é a média dos minutos de parada das quebras concluídas, usada como aproximação do tempo de reparo. MTBF divide as horas planejadas menos as paradas em horas pelo número de quebras. Disponibilidade divide essas horas restantes pelas planejadas. Os dois últimos indicadores consideram todas as categorias e ficam sem valor quando o recorte exige outra base de horas. Em prévia local importada, informe as horas do recorte manualmente.

A amostra contém 7 quebras, 180 minutos e disponibilidade de 98,21%. Ao filtrar Prensa A, espere 3 quebras e 95 minutos.

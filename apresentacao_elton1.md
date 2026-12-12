# Roteiro de apresentação — Controle de finanças

Duração aproximada: 5 a 7 minutos. Comece com a aplicação aberta e deixe o código disponível no Codespace.

## 1. Apresentar a proposta

**Na tela:** mostre o título e a aba Lançamentos.

**Fala:**

“Esta aplicação é um exemplo de controle de finanças desenvolvido em React. Usei receitas, despesas e orçamento mensal como contexto para demonstrar os seis componentes pedidos: abas, menu suspenso, paginação, barra de progresso, acordeão e notificação toast.

A proposta é simples: os dados são fictícios e já estão definidos no código. A página permite consultar e filtrar esses lançamentos e visualizar o uso de um orçamento.”

## 2. Demonstrar lançamentos, filtro e paginação

**Na tela:** mantenha o filtro em Todos. Mostre a primeira página, clique em Próxima e depois no número 1.

**Fala:**

“A lista possui oito lançamentos e exibe quatro por página. A indicação abaixo mostra quais registros estão sendo apresentados. Na primeira página, Anterior fica desabilitado. Na última, Próxima fica desabilitado. Também posso navegar diretamente pelos números.”

**Na tela:** vá novamente à página 2, abra o filtro e selecione Receitas. Depois selecione Despesas. Abra o menu e clique fora dele. Por fim, volte a Todos.

**Fala:**

“O menu suspenso filtra os registros por tipo. Receitas mostra os dois recebimentos; Despesas mostra os seis gastos. Quando altero o filtro, a lista volta à primeira página. Isso evita manter uma página que não existe no novo resultado. O menu fecha quando escolho uma opção e também quando clico fora.”

## 3. Demonstrar orçamento e acordeão

**Na tela:** clique na aba Orçamento e aponte os valores e a barra.

**Fala:**

“As abas organizam os dois conteúdos na mesma página. Aqui, as despesas dos lançamentos somam R$ 1.500,00 e o limite mensal é de R$ 2.000,00. O percentual é calculado dividindo 1.500 por 2.000 e multiplicando por 100. Portanto, a barra apresenta 75% do orçamento utilizado. As receitas não entram nesse cálculo.”

**Na tela:** abra Sobre os lançamentos; depois abra Como funciona o orçamento?; clique novamente no segundo título para fechar.

**Fala:**

“O acordeão apresenta informações complementares. Cada título abre seu conteúdo com uma transição. Apenas um item fica aberto por vez, e clicar novamente no item aberto fecha o painel.”

## 4. Demonstrar toast e responsividade

**Na tela:** volte a Lançamentos, clique em Concluir revisão e feche a mensagem pelo ×. Clique novamente e espere cinco segundos.

**Fala:**

“O botão Concluir revisão apresenta uma notificação temporária. Posso fechá-la manualmente ou aguardar cinco segundos para que desapareça. É uma confirmação visual da ação, sem alterar os dados da lista.”

**Na tela:** mostre rapidamente a aplicação em larguras de celular, tablet e desktop. Use o visualizador responsivo ou redimensione a janela. Mostre também a página no Opera e no Safari, se ambos estiverem disponíveis para a gravação.

**Fala:**

“Em telas menores, o filtro e a paginação se reorganizam verticalmente. A página mantém as mesmas funções. Os controles também podem ser acessados pelo teclado, com indicação visível de foco.”

## 5. Mostrar a entrada da aplicação e os dados

**No código:** abra `src/main.jsx`, `src/App.js`, `src/sampleTransactions.js` e `src/FinancePage.jsx`, nessa ordem.

**Fala:**

“O arquivo main.jsx conecta o React ao elemento root do HTML, importa o CSS e renderiza App. O StrictMode auxilia a identificar problemas durante o desenvolvimento.

App.js é o componente principal e renderiza FinancePage com createElement, que cria o elemento React.

Em sampleTransactions.js ficam os oito registros. Cada um possui identificador, descrição, tipo e valor. Os valores estão em centavos: por exemplo, 300000 representa R$ 3.000,00. A função formatCurrency divide por 100 e formata a exibição em reais.

FinancePage reúne os componentes. Ela calcula as despesas com filter e reduce, prepara o conteúdo das abas e mantém o estado da notificação. Os componentes recebem dados e funções por props. Assim, posso reutilizá-los passando outros conteúdos.”

## 6. Explicar os seis componentes

**No código:** abra `src/components/Tabs.jsx`.

**Fala:**

“Tabs recebe uma lista de abas e usa useState para guardar a selecionada. O clique atualiza esse estado, e o conteúdo correspondente fica visível. Os atributos ARIA relacionam cada aba ao seu painel. As setas do teclado também mudam a seleção.”

**No código:** mostre `src/TransactionList.jsx`, depois `src/components/Dropdown.jsx` e `src/components/Pagination.jsx`.

**Fala:**

“TransactionList guarda o filtro e a página atual em estados separados. Primeiro filtra os dados; depois, slice seleciona os quatro registros da página. A função changeType altera o tipo e retorna à página 1.

Dropdown recebe opções, valor selecionado e a função onChange. Seu estado open controla a abertura. O useEffect registra os eventos que fecham o menu quando a interação ocorre fora dele e remove esses eventos quando deixam de ser necessários. As referências permitem controlar o foco pelo teclado.

Pagination recebe a página atual, o total de páginas e onPageChange. Ela não precisa conhecer os lançamentos: apenas chama a função recebida quando o usuário navega e desabilita os botões nos limites.”

**No código:** abra `src/components/ProgressBar.jsx` e `src/components/Accordion.jsx`.

**Fala:**

“ProgressBar recebe o percentual e o rótulo por props. O valor é limitado entre zero e cem e define a largura do preenchimento.

Accordion recebe os títulos e conteúdos. O estado expandedId guarda o identificador do item aberto. Ao selecionar outro item, esse identificador muda; ao selecionar o mesmo, ele volta a null. O useId ajuda a gerar identificadores únicos para relacionar os botões aos painéis.”

**No código:** abra `src/components/Toast.jsx` e retorne brevemente ao estado toast em `src/FinancePage.jsx`.

**Fala:**

“Toast recebe a mensagem e a função de fechamento. Sem mensagem, não renderiza conteúdo. Quando aparece, useEffect inicia um temporizador de cinco segundos. A função de limpeza cancela esse temporizador quando necessário.

O botão e o temporizador chamam onDismiss. Em FinancePage, essa função coloca o estado em null.”

## 7. Mostrar o CSS e encerrar

**No código:** abra `src/styles.css`. Mostre `.app`, `.table-container`, `:focus-visible` e as duas media queries no final.

**Fala:**

“A estilização usa CSS puro, com fundo branco, texto escuro e fonte Arial. A página tem largura máxima e espaçamento lateral. A tabela permite rolagem horizontal quando necessário.

A media query de 560 pixels reorganiza os elementos nas telas menores. Há estilo de foco para navegação por teclado e respeito à preferência de movimento reduzido.

Com isso, os seis componentes funcionam em um exemplo único de finanças. A separação dos arquivos permite entender o papel de cada componente e reutilizá-lo com outros dados.”

# Safra News — robô de artes

Gera as artes dos posts do Instagram do Safra News (1080×1350) com a logo, o modelo padrão e uma foto real.

## Como funciona

1. O Claude pesquisa as notícias da semana e grava um **pedido** em `pedidos/AAAA-MM-DD-nome.json`.
2. Ao chegar um pedido novo, o GitHub Actions roda `modelo/gerar_artes.py`:
   - usa a foto indicada (`foto`, `foto_url`) ou busca uma foto de **licença livre** no Wikimedia Commons (`foto_busca`);
   - escreve o crédito da foto (autor e licença) na própria arte;
   - salva as artes em `artes/<nome-do-pedido>/` com um `creditos.json`.
3. O endereço público de cada arte (`https://raw.githubusercontent.com/ronaldofmk/safra-news-artes/main/artes/...png`) é enviado ao Buffer, que publica no Instagram.

## Perfil e tom

- `conta/SOBRE-A-CONTA.md`: nicho, público, objetivo e modo de publicação (aprovação).
- `conta/MEU-TOM.md`: o tom "Jornal do campo" usado em todas as legendas.
A tarefa semanal lê esses dois arquivos antes de escrever.

## Formatos gerados

Para cada post o robô gera:
- `ID.png`: feed (1080×1350);
- `ID-story.png`: stories (1080×1920), com o conteúdo dentro da área segura do Instagram e o convite "Leia a matéria completa no feed".

## Ajustes de enquadramento

- `foto_posicao`: qual parte da foto aparece (ex.: "15% center").
- `foto_subir`: sobe a foto em pixels, quando o assunto está na parte de baixo.
- `foto_inteira`: mostra a foto horizontal inteira no topo da arte (bom para animais e cenas largas); `foto_topo` (feed) e `foto_topo_story` (story) ajustam a altura.

- `foto_story`: arquivo de foto só para o Story, quando o corte do feed esconde o assunto.

## Logo

Dois estilos padrão, escolhidos automaticamente pela claridade do topo da foto:
- `fundo`: selo branco com a logo original (fotos com topo claro);
- `sem-fundo`: logo direto sobre a foto, com "Safra" e a folha em branco e sombra suave (fotos com topo escuro ou colorido).
Para forçar um deles, use `"logo_estilo": "fundo"` ou `"sem-fundo"` no post.

## Categorias

`clima`, `chuva`, `preco`, `bovino`, `caprino`, `fruticultura`, `inovacao`, `curiosidade`, `resumo`, `regras`, `credito`, `piscicultura`.

## Regra de ouro das fotos (PRIORIDADE INEGOCIÁVEL)

A foto precisa **representar fielmente a notícia**: quem olha a foto tem que entender o assunto antes de ler o título.
- Desmatamento → área desmatada, troncos derrubados, queimada. Não vale colheita ou paisagem genérica.
- Chuva → nuvens de chuva, chuva caindo, açude sangrando. Não vale mato ou paisagem sem céu de chuva.
- Animal (boi, ovino, caprino) → o animal de frente ou de lado, com a cabeça visível na parte de cima da arte (o texto cobre a metade de baixo). Não vale animal de costas ou com a cara escondida.
- Preço/mercado → o produto ou o animal do preço.
Se nenhuma candidata cumprir isso, refaça a busca com outros termos (português e inglês) até achar. Nunca publique com foto "mais ou menos".

A foto **sempre precisa ter contexto com a notícia**: o mesmo lugar, evento, projeto, produto ou animal de que a notícia fala.
Ordem de preferência:
1. Foto do próprio fato (evento, local, projeto), de licença livre ou de assessoria de imprensa oficial com crédito.
2. Foto livre do mesmo lugar/cidade/região da notícia.
3. Foto livre do mesmo tema (só se 1 e 2 não existirem), marcada como "imagem ilustrativa" na legenda.
Nunca usar: foto genérica sem relação, foto de outro estado/evento com nome visível, foto de pessoas tirada de reportagem sobre outro assunto.

## Fontes de foto permitidas

Banco de imagens próprio, Wikimedia Commons (CC0, CC BY, CC BY-SA, domínio público), Agência Brasil (CC BY), Unsplash, Pexels e Pixabay. Sempre com crédito.

Fonte tipográfica: Montserrat (SIL Open Font License, ver `modelo/fontes/OFL-Montserrat.txt`).

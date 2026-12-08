# Safra News — robô de artes

Gera as artes dos posts do Instagram do Safra News (1080×1350) com a logo, o modelo padrão e uma foto real.

## Como funciona

1. O Claude pesquisa as notícias da semana e grava um **pedido** em `pedidos/AAAA-MM-DD-nome.json`.
2. Ao chegar um pedido novo, o GitHub Actions roda `modelo/gerar_artes.py`:
   - usa a foto indicada (`foto`, `foto_url`) ou busca uma foto de **licença livre** no Wikimedia Commons (`foto_busca`);
   - escreve o crédito da foto (autor e licença) na própria arte;
   - salva as artes em `artes/<nome-do-pedido>/` com um `creditos.json`.
3. O endereço público de cada arte (`https://raw.githubusercontent.com/ronaldofmk/safra-news-artes/main/artes/...png`) é enviado ao Buffer, que publica no Instagram.

## Categorias

`clima`, `chuva`, `preco`, `bovino`, `caprino`, `fruticultura`, `inovacao`, `curiosidade`, `resumo`.

## Fontes de foto permitidas

Banco de imagens próprio, Wikimedia Commons (CC0, CC BY, CC BY-SA, domínio público), Agência Brasil (CC BY), Unsplash, Pexels e Pixabay. Sempre com crédito.

Fonte tipográfica: Montserrat (SIL Open Font License, ver `modelo/fontes/OFL-Montserrat.txt`).

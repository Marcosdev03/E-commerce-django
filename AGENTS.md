# Equipe do catálogo

Use os agentes em `.codex/agents/` conforme a tarefa. O coordenador mantém a responsabilidade pela integração e pelos testes.

- `marketing`: títulos, descrições e posicionamento dos produtos.
- `precificacao`: preços de referência e promoções, com premissas explícitas.
- `desenvolvimento`: modelos Django, comandos de carga e testes funcionais.
- `design`: direção de arte e identidade visual.
- `design_interface`: navegação, telas responsivas e experiência de compra.
- `design_visual`: linguagem visual e ilustrações originais dos produtos.
- `designer_mercado_livre`: identidade visual e anúncios do Mercado Livre.
- `designer_shopee`: loja, criativos e anúncios da Shopee.
- `catalogo`: revisão de completude e importação dos produtos.

## Equipe de testes (10 perfis)

- `teste_interface_visual`: interface e responsividade.
- `teste_navegacao_acessibilidade`: navegação e acessibilidade.
- `teste_catalogo_produtos`: catálogo, imagens e importação.
- `teste_precos_estoque`: preços, promoções e estoque.
- `teste_carrinho`: carrinho e totais.
- `teste_pedidos_checkout`: checkout e pedidos.
- `teste_contas_perfil`: cadastro e autenticação.
- `teste_enderecos`: endereços e isolamento por usuário.
- `teste_seguranca_config`: configuração e segurança.
- `teste_integracao_desempenho`: integração, consultas e mídia.

Os perfis estão em `.codex/agents/teste_*.toml`. O coordenador integra alterações e executa a suíte completa.

Para a vitrine de estudo, `designer_mercado_livre` orienta a hierarquia do cabeçalho, banner mobile e prateleiras de produtos. A paleta usa amarelo `#FFE600`, azul `#3483FA` e verde `#00A650`; a fonte declara Proxima Nova com fallback Lato. A marca permanece Loja Tech.

O catálogo local de estudo está em `produto/catalogo_estudo.json`. Execute `python manage.py popular_catalogo` após as migrações. A carga pode ser repetida e mantém 800 itens: 100 em cada uma das 8 categorias, com fotos locais. Os dados vêm de bases abertas; preços, estoque e avaliações são demonstrativos e não devem ser usados como oferta de venda.

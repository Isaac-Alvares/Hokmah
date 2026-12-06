# Hokmah

Hokmah – leitura da Bíblia ligada às pregações da 1ª Igreja Congregacional de Santa Cruz.

## Créditos

Texto bíblico: Bíblia Livre (BLIVRE), Copyright © Diego Santos, Mario Sérgio e Marco Teles, 2018, licença Creative Commons Atribuição 4.0 Brasil.
## Pregações novas (toda semana)

- Toda segunda às 9h (Brasília) a ação **Buscar pregações novas** olha as últimas transmissões do canal e abre uma issue com o rótulo `nova-pregacao` para cada vídeo que ainda não está no site. Dá para rodar na hora em *Actions → Buscar pregações novas → Run workflow*.
- Para publicar, comente na issue `aprovar` (ou `aprovar Romanos 8.1-11` para corrigir a passagem). Linhas como `Pregador: Rev. Nome` corrigem os outros campos. `não é pregação` descarta o vídeo (fica em `dados/ignorados.json`).
- A ação **Aplicar revisão** grava em `dados/indice.json`, faz o commit e fecha a issue. O site e o app pegam a novidade sozinhos.

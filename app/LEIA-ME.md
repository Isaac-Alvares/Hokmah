# App Android do Hokmah

Projeto Capacitor que empacota o site (index.html + dados/) num APK.
O app abre offline com os dados embutidos e, quando há internet, busca
`dados/` do site publicado, então pregações novas aparecem sem reinstalar.

Gerar o APK:

    npm install
    npm run sync
    cd android && HOKMAH_KEYSTORE_PROPS=/caminho/keystore.properties ./gradlew assembleRelease

A chave de assinatura não fica no repositório. Use sempre a mesma chave,
senão o Android não instala a atualização por cima da versão anterior.
A cada nova versão, aumente `versionCode` em android/app/build.gradle.

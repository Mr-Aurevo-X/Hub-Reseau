Confidentialité — PC Command | Network

Pas de télémétrie, pas de statistiques, pas de compte. L’éditeur n’a aucun serveur pour cette app et ne reçoit aucune donnée. Toute connexion à internet révèle au moins ton adresse IP publique au serveur contacté.

Connexion automatique
- À chaque démarrage : api.github.com, pour vérifier la dernière version (rien n’est téléchargé). Désactivable avec l’option ci-dessus.

Seulement si tu les actives (Traffic, vérifs de réputation, désactivées par défaut)
- urlhaus-api.abuse.ch : le nom d’hôte ou l’IP vérifié. Une fois activé, chaque nouvel hôte distant vu par Traffic est vérifié automatiquement.
- api.abuseipdb.com : l’adresse IPv4 vérifiée et ta propre clé API, seulement si tu en as saisi une.

Seulement quand tu les lances
- Ping, traceroute, test de port, résolution DNS : l’hôte que tu saisis.
- Préréglages DNS : règlent le DNS de Windows sur Cloudflare, Google ou Quad9 ; ton PC y envoie ensuite toutes ses requêtes DNS.

Ouverts dans ton navigateur : github.com, discord.com, et pour un hôte dans Traffic : virustotal.com, talosintelligence.com, abuseipdb.com, urlhaus.abuse.ch.

Local uniquement : le serveur de métriques du tableau de bord écoute sur 127.0.0.1 et demande une clé créée à chaque démarrage. WebView2 tourne en mode privé.

Stocké sur ton PC : l’app tourne en administrateur et garde ses données dans C:\ProgramData\Mr-Aurevo-X\Hub-Reseau\Data\<ton SID utilisateur>\ (son user-settings.json, RoadWay-X\ avec les données Traffic et ta clé AbuseIPDB en clair, hosts-backups\, hosts-profiles\, exports\), que seuls les administrateurs peuvent modifier. Elle ne fait que lire %LOCALAPPDATA%\Mr-Aurevo-X\ (le user-settings.json partagé, les données des anciennes versions, copiées une fois). Les anciennes versions écrivaient aussi %LOCALAPPDATA%\PCCommand\ et un dossier SiteCheck\ vide. Les chemins sont listés plus haut avec un bouton de copie.

Pour tout effacer : annule les changements système que tu as faits (DNS, hosts, pare-feu, proxy), désinstalle ou supprime le dossier de l’app, puis supprime les dossiers ci-dessus. Détails complets : PRIVACY.md.

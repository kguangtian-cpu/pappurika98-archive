# パップリカ98円 配信アーカイブ（非公式）

[パップリカ98円](https://www.youtube.com/@pappurika98yen)のYouTube配信・動画・ショートを探せる、非公式のアーカイブサイトです。

- `site/` サイト本体
- `scripts/build_data.py` スプレッドシートを読み、検査してデータを作る
- `.github/workflows/deploy.yml` 毎朝の自動更新と公開

データはリポジトリに保存せず、公開のたびにシートから作ります。シートの形式がおかしいときは更新を中止し、サイトは前回の内容のまま残ります。

すぐに更新したいときは、Actionsの「サイトを更新して公開」から「Run workflow」を押してください。

from django.apps import AppConfig
from django.db.models.signals import post_migrate



class EcoEarthConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'eco_earth'

# migrateを行うたびにcheck_itemsが生成されてしまう。なので以下のコードはメモにしとく
    def ready(self): 
        import eco_earth.signals       
    #     post_migrate.connect(load_initial_data, sender=self)



# def load_initial_data(sender, **kwargs):
#     from .models import CheckItem
    
#     check_items = [
#     "買い物でエコバッグを持参した",
#     "出かける際、マイボトルを持参した。",
#     "自動車を利用せず、公共交通機関を利用した",
#     "自転車や歩行で移動した",
#     "エレベーターを利用せず階段を使った",
#     "冷暖房の温度をセーブして節電した",
#     "余分な照明や電源を消した",
#     "お湯や水を流しっぱなしにしないで、こまめにとめた",
#     "ゴミの分別をしっかり行った",
#     "ごはんを残さず食べた",
#     "リサイクル可能な物をリサイクルするように心掛けた",
#     "お風呂は冷めないうちに、みんなで続けて入った",
#     "お店で消費期限が近い食品を購入した",
#     "冷蔵庫の食材をチェックし、買うものを決めてから買い物に出かけた",
#     "野菜は旬のものを選んで食べた",
#     "シャンプーや洗剤などを適量に使った",
#     "環境学習に取り組んだ",
#     "ゴミ拾いなどのボランティア活動に参加した",
#     "エコ商品を使うように心掛けた(エコマークがついたものなど)",
#     "自動車を使用する場合はエコドライブを心掛けた(使用しない場合はチェック)",
#     ]
#     for item_name in check_items:
#         CheckItem.objects.create(item_name=item_name)
# ここまで
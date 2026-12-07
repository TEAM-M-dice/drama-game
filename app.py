
import random
import os
import uuid
from copy import deepcopy
from threading import RLock
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False

ABILITIES = ["演技", "創作", "技術"]
ROLES = {"表演者": "表演", "編劇": "創作", "舞台技術": "技術", "全能型學生": "全能"}
BOARD = [
    "起點",
    # 底部：由左往右
    "資源", "事件", "任務", "空白", "場景", "資源", "事件", "機會", "場景", "任務", "事件", "場景",
    # 右側：由下往上
    "空白", "任務", "事件", "資源",
    # 中段：由右往左
    "場景", "事件", "任務", "機會", "場景", "資源", "事件", "場景", "機會", "事件", "任務", "場景",
    # 左側：由下往上
    "空白", "事件", "資源",
    # 頂部：由左往右
    "場景", "機會", "任務", "場景", "事件", "空白", "資源", "場景", "機會", "事件",
    "終點"
]
SCENES = {
    "表演教室": "用表情和動作呈現一個情境",
    "劇本創作教室": "想出一個故事，並說出故事開端",
    "舞蹈教室": "運用肢體動作即興表演",
    "排練場": "與另一位玩家合作情境",
    "影視拍攝現場": "面對鏡頭完成一句指定台詞",
    "化妝間": "說出一場演出最喜歡的妝造",
    "圖書館": "說出一本關於表演類型的書籍",
    "學生休息區": "靈感點數 +2",
    "宿舍": "靈感點數 +2"
}
EVENT_CARDS = [
    ("臨時換角", "演技", -1), ("忘記帶劇本", "靈感", -1), ("排練超時", "移動", -1),
    ("道具損壞", "支付靈感2，否則技術-1", 0), ("演出服裝出錯", "支付靈感1", 0),
    ("忘詞危機", "演技", -1), ("老師突然抽考", "創作或演技", -1), ("燈光故障", "技術", -1),
    ("演員臨時請假", "支付靈感1", 0), ("劇本大修改", "創作", -1), ("觀眾反應冷淡", "分數", -1),
    ("排練意外順利", "任選能力", 1), ("同學熱心幫忙", "靈感", 2),
    ("設備突然故障", "技術達3免除，否則支付靈感1", 0), ("臨時加演", "演技及分數", 1)
]
TASK_CARDS = [
    ("即興表演", "演技", 2), ("情緒切換", "演技", 2), ("無聲演出", "演技", 2),
    ("角色模仿", "演技及靈感", 1), ("台詞挑戰", "演技", 2), ("劇本創作", "創作", 2),
    ("故事接龍", "創作", 2), ("劇名發想", "創作及靈感", 1), ("角色設定", "創作", 2),
    ("劇情反轉", "創作", 2), ("改編故事", "創作", 2), ("台詞接龍", "創作及靈感", 1),
    ("舞台設計", "技術", 2), ("燈光配置", "技術", 2), ("音效設計", "技術", 2),
    ("道具準備", "技術", 2), ("服裝搭配", "技術及靈感", 1), ("舞台危機", "技術", 2),
    ("宣傳設計", "創作及技術", 1), ("公演企劃", "技術", 2)
]
OPPORTUNITY_CARDS = [
    ("獲得試鏡機會", "演技", 2), ("名師指導", "任選能力", 2), ("劇本靈感", "創作", 2),
    ("舞台經驗", "技術及演技", 1), ("演出獲得好評", "分數", 3), ("獲得贊助", "靈感", 3),
    ("找到好夥伴", "任選能力及靈感", 1), ("排練室空檔", "演技及創作", 1),
    ("靈感大爆發", "創作", 3), ("設備升級", "技術", 3), ("受邀參加藝術節", "分數及移動", 2),
    ("臨時救援成功", "任選能力", 2), ("觀眾滿座", "靈感", 3), ("作品入選", "創作及分數", 2),
    ("站上夢想舞台", "任選兩項能力及分數", 3)
]

GAMES = {}
LOCK = RLock()

def public_player(p):
    return {k: deepcopy(v) for k, v in p.items() if not k.startswith("_")}

def snapshot(g):
    players = [public_player(p) for p in g["players"]]
    return {
        "game_id": g["id"], "version": g["version"], "players": players,
        "current_index": g["current_index"], "round": g["round"],
        "game_over": g["game_over"], "log": g["log"][-12:],
        "board": BOARD, "winner": g.get("winner"),
        "pending": deepcopy(g.get("pending"))
    }

def new_game(payload):
    names = payload.get("names") or ["玩家1", "玩家2"]
    roles = payload.get("roles") or ["表演者", "編劇"]
    if not isinstance(names, list) or not 2 <= len(names) <= 4:
        raise ValueError("玩家人數必須為 2～4 人。")
    if len(roles) != len(names) or any(r not in ROLES for r in roles):
        raise ValueError("請為每位玩家選擇有效角色。")
    clean_names = []
    for i, name in enumerate(names):
        name = str(name).strip()[:12] or f"玩家{i+1}"
        clean_names.append(name)
    players = []
    for name, role in zip(clean_names, roles):
        players.append({
            "name": name, "role": role, "position": 0,
            "演技": 1, "創作": 1, "技術": 1, "靈感": 3,
            "score": 0, "task_count": 0, "finished": False,
            "first_task": False, "skip_move": False,
            "claimed_tasks": [], "score_breakdown": {"任務": 0, "演出": 0, "其他": 0, "能力": 0}
        })
    return {"id": str(uuid.uuid4()), "version": 0, "players": players,
            "current_index": 0, "round": 1, "game_over": False, "log": ["遊戲開始！祝各位順利完成畢業公演。"],
            "pending": None, "winner": None}

def change_ability(p, ability, amount):
    if ability not in ABILITIES:
        raise ValueError("能力選擇無效。")
    p[ability] = max(0, p[ability] + int(amount))

def role_bonus(p, ability):
    role = ROLES[p["role"]]
    target = {"表演": "演技", "創作": "創作", "技術": "技術"}.get(role)
    if target == ability:
        p[ability] += 1
    elif role == "全能" and not p["first_task"]:
        # 全能型學生第一次成功任務時，獲得所選任一能力 +1。
        p["pending_choice"] = "全能型學生首次任務獎勵：選擇一項能力 +1"
        p["first_task"] = True

def apply_task(p, card, choice=None, force_success=None):
    name, category, reward = card
    if name in p["claimed_tasks"]:
        return {"type": "task_duplicate", "message": f"「{name}」已領取過獎勵，本次不重複發放。", "card": name}
    success = bool(force_success) if force_success is not None else random.choice([True, False])
    if not success:
        if name == "無聲演出":
            p["靈感"] += 1
            return {"type": "task_fail", "message": "挑戰未成功，但「無聲演出」失敗仍獲得靈感 +1。", "card": name}
        return {"type": "task_fail", "message": f"「{name}」挑戰未成功，沒有獲得獎勵。", "card": name}
    if category in ("演技", "創作", "技術"):
        p[category] += reward
        role_bonus(p, category)
    elif category == "演技及靈感":
        p["演技"] += reward; p["靈感"] += 1; role_bonus(p, "演技")
    elif category == "創作及靈感":
        p["創作"] += reward; p["靈感"] += 1; role_bonus(p, "創作")
    elif category == "技術及靈感":
        p["技術"] += reward; p["靈感"] += 1; role_bonus(p, "技術")
    elif category == "創作及技術":
        p["創作"] += 1; p["技術"] += 1; role_bonus(p, "創作")
    if p.get("pending_choice"):
        if choice not in ABILITIES:
            choice = "演技"
        p[choice] += 1
        p.pop("pending_choice", None)
    p["score"] += 2
    p["score_breakdown"]["任務"] += 2
    p["task_count"] += 1
    p["claimed_tasks"].append(name)
    return {"type": "task_success", "message": f"任務「{name}」完成！能力提升並獲得 2 分。", "card": name, "reward": 2}

def apply_event(p, card, choice=None):
    name = card[0]
    msg = f"事件卡：{name}。"
    if name in ("臨時換角", "忘詞危機"): change_ability(p, "演技", -1)
    elif name == "忘記帶劇本": p["靈感"] = max(0, p["靈感"] - 1)
    elif name == "排練超時": p["skip_move"] = True
    elif name == "道具損壞":
        if p["靈感"] >= 2: p["靈感"] -= 2
        else: change_ability(p, "技術", -1)
    elif name in ("演出服裝出錯", "演員臨時請假"): p["靈感"] = max(0, p["靈感"] - 1)
    elif name == "老師突然抽考": change_ability(p, choice if choice in ("創作", "演技") else "演技", -1)
    elif name == "燈光故障": change_ability(p, "技術", -1)
    elif name == "劇本大修改": change_ability(p, "創作", -1)
    elif name == "觀眾反應冷淡":
        p["score"] -= 1; p["score_breakdown"]["其他"] -= 1
    elif name == "排練意外順利": change_ability(p, choice if choice in ABILITIES else "演技", 1)
    elif name == "同學熱心幫忙": p["靈感"] += 2
    elif name == "設備突然故障":
        if p["技術"] < 3: p["靈感"] = max(0, p["靈感"] - 1)
        else: msg += "技術達 3，免除效果。"
    elif name == "臨時加演":
        p["演技"] += 1; p["score"] += 1; p["score_breakdown"]["其他"] += 1
    return {"type": "event", "message": msg, "card": name}

def apply_opportunity(p, card, choice=None, second_choice=None):
    name = card[0]
    msg = f"機會卡：{name}。"
    if name == "獲得試鏡機會": p["演技"] += 2
    elif name == "名師指導": change_ability(p, choice if choice in ABILITIES else "演技", 2)
    elif name == "劇本靈感": p["創作"] += 2
    elif name == "舞台經驗": p["技術"] += 1; p["演技"] += 1
    elif name == "演出獲得好評": p["score"] += 3; p["score_breakdown"]["其他"] += 3
    elif name == "獲得贊助": p["靈感"] += 3
    elif name == "找到好夥伴":
        change_ability(p, choice if choice in ABILITIES else "演技", 1); p["靈感"] += 1
    elif name == "排練室空檔": p["演技"] += 1; p["創作"] += 1
    elif name == "靈感大爆發": p["創作"] += 3
    elif name == "設備升級": p["技術"] += 3
    elif name == "受邀參加藝術節":
        p["score"] += 2; p["score_breakdown"]["其他"] += 2
        p["position"] = min(p["position"] + 2, len(BOARD)-1)
    elif name == "臨時救援成功": change_ability(p, choice if choice in ABILITIES else "演技", 2)
    elif name == "觀眾滿座": p["靈感"] += 3
    elif name == "作品入選": p["創作"] += 2; p["score"] += 2; p["score_breakdown"]["其他"] += 2
    elif name == "站上夢想舞台":
        first = choice if choice in ABILITIES else "演技"
        second = second_choice if second_choice in ABILITIES and second_choice != first else next(a for a in ABILITIES if a != first)
        p[first] += 1; p[second] += 1
        p["score"] += 3; p["score_breakdown"]["其他"] += 3
    return {"type": "opportunity", "message": msg, "card": name}

def resolve_tile(p, choice=None, second_choice=None, force_success=None):
    tile = BOARD[p["position"]]
    if tile == "任務":
        card = random.choice(TASK_CARDS)
        result = apply_task(p, card, choice, force_success)
        result["tile"] = tile
        result["card_type"] = "任務卡"
        result["card_title"] = card[0]
        result["card_detail"] = f"挑戰類型：{card[1]}｜獎勵：{card[2]}"
        return result
    if tile == "事件":
        card = random.choice(EVENT_CARDS)
        result = apply_event(p, card, choice)
        result["tile"] = tile
        result["card_type"] = "事件卡"
        result["card_title"] = card[0]
        result["card_detail"] = f"事件效果：{card[1]}｜數值：{card[2]}"
        return result
    if tile == "機會":
        card = random.choice(OPPORTUNITY_CARDS)
        result = apply_opportunity(p, card, choice, second_choice)
        result["tile"] = tile
        result["card_type"] = "機會卡"
        result["card_title"] = card[0]
        result["card_detail"] = f"機會效果：{card[1]}｜獎勵數值：{card[2]}"
        return result
    if tile == "資源":
        ability = choice if choice in ABILITIES + ["靈感"] else "靈感"
        p[ability] += 1
        return {"type": "resource", "message": f"資源格：{ability} +1。", "tile": tile, "ability": ability, "delta": 1}
    if tile == "場景":
        scene = random.choice(list(SCENES.items()))
        if scene[0] in ("學生休息區", "宿舍"):
            p["靈感"] += 2
        return {"type": "scene", "message": f"場景：{scene[0]}｜{scene[1]}", "tile": tile,
                "scene": scene[0], "scene_detail": scene[1],
                "card_type": "場景效果", "card_title": scene[0], "card_detail": scene[1]}
    if tile == "終點":
        p["finished"] = True
        if not p.get("stage_awarded"):
            p["score"] += 10
            p["score_breakdown"]["演出"] += 10
            p["stage_awarded"] = True
        return {"type": "stage_show", "message": "畢業公演完成！正式演出獲得 10 分。", "tile": tile, "score": 10}
    if tile == "空白":
        return {"type": "empty", "message": "這是一格空白路段，沒有任務、事件或卡牌效果。", "tile": tile}
    return {"type": "start", "message": "回到起點。", "tile": tile}

def finish_if_needed(g):
    if all(p["finished"] for p in g["players"]):
        for p in g["players"]:
            ability_points = (p["演技"] + p["創作"] + p["技術"]) // 3
            p["score"] += ability_points
            p["score_breakdown"]["能力"] = ability_points
        ordered = sorted(g["players"], key=lambda p: p["score"], reverse=True)
        high = ordered[0]["score"]
        g["winner"] = [p["name"] for p in ordered if p["score"] == high]
        g["game_over"] = True
        g["log"].append("所有玩家完成畢業公演，遊戲結束！")
        return
    # Move clockwise to next unfinished player.
    n = len(g["players"])
    for _ in range(n):
        g["current_index"] = (g["current_index"] + 1) % n
        if not g["players"][g["current_index"]]["finished"]:
            break
    if g["current_index"] == 0:
        g["round"] += 1

def do_turn(g, payload):
    if g["game_over"]: raise ValueError("遊戲已結束。")
    p = g["players"][g["current_index"]]
    if p["finished"]: raise ValueError("此玩家已完成公演。")
    dice = random.randint(1, 6)
    steps = dice
    if p["skip_move"]:
        steps = max(0, steps - 1); p["skip_move"] = False
    old = p["position"]
    if old in (5, 20) and steps % 2 == 0:
        steps += 1
    p["position"] = min(old + steps, len(BOARD)-1)
    result = resolve_tile(p, payload.get("choice"), payload.get("second_choice"), payload.get("force_success"))
    result["dice"] = dice
    result["from"] = old
    result["to"] = p["position"]
    g["log"].append(f"{p['name']} 擲出 {dice} 點，移動至第 {p['position']+1} 格「{BOARD[p['position']]}」：{result['message']}")
    finish_if_needed(g)
    g["version"] += 1
    return result

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/new")
def api_new():
    try:
        g = new_game(request.get_json(silent=True) or {})
        with LOCK: GAMES[g["id"]] = g
        return jsonify(snapshot(g))
    except (ValueError, TypeError) as e:
        return jsonify({"error": str(e)}), 400

@app.get("/api/state/<game_id>")
def api_state(game_id):
    with LOCK:
        g = GAMES.get(game_id)
        if not g: return jsonify({"error": "找不到這局遊戲。"}), 404
        return jsonify(snapshot(g))

@app.post("/api/turn/<game_id>")
def api_turn(game_id):
    payload = request.get_json(silent=True) or {}
    with LOCK:
        g = GAMES.get(game_id)
        if not g: return jsonify({"error": "找不到這局遊戲。"}), 404
        if payload.get("version") != g["version"]:
            return jsonify({"error": "遊戲狀態已更新，請使用最新畫面再操作。", "state": snapshot(g)}), 409
        try:
            result = do_turn(g, payload)
            return jsonify({"result": result, "state": snapshot(g)})
        except ValueError as e:
            return jsonify({"error": str(e), "state": snapshot(g)}), 400

@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "找不到指定資源。"}), 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)

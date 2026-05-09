import json
from datetime import datetime

import pandas as pd
import requests
import streamlit as st
from openai import OpenAI

DEEPSEEK_KEY = "sk-e3953a7e22db4468bf72ae0e1e52fe0e"

# 核桃数据平台登录 Token（约每7天过期，过期后重新从 Chrome 复制 cURL 更新这里）
HETAO_JWT = "eyJhbGciOiJIUzUxMiJ9.eyJ0b2tlbl91c2VyX25hbWUiOiJ5YW5nZGVoZW4iLCJ0b2tlbl9jcmVhdGVfdGltZSI6MTc3ODI1NTU1ODg0OSwic3ViIjoieWFuZ2RlaGVuIiwiZXhwIjoxNzc4ODYwMzU4LCJ0b2tlbl91c2VyX3Bhc3N3b3JkIjoiTERBUCJ9.P9ikRnH8g9md5boqhlHxKKL7uxs7uyTxvV3gSWwRKXWnCi6qvFELv_3nKj7GYLat4uw1_NE_ZhdiQBRxhQkcFg"

API_URL = "https://data.corp.hetao101.com/dc-api-gateway/v3/views/3260/getdata"
API_PARAMS = {"dashboardId": "3883", "itemId": "22199", "env": "prod"}

AGGREGATORS = [
    {"column": "最后在班人数", "isCalculated": True, "expression": "count(distinct user_id)"},
    {"column": "加微率", "isCalculated": True, "expression": "count(distinct if(is_add_wx = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "2h加微率", "isCalculated": True, "expression": "count(distinct if(is_2h_first_current_add_wx = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "24h加微率", "isCalculated": True, "expression": "count(distinct if(is_24h_first_current_add_wx = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "登录率", "isCalculated": True, "expression": "count(distinct if(is_login = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "24h登录率", "isCalculated": True, "expression": "count(distinct if(is_24h_first_login = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "准备课到课率", "isCalculated": True, "expression": "count(distinct if(is_unit0_attend = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "家长会预约率", "isCalculated": True, "expression": "count(distinct if(is_parent_live_book = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "家长会到播率", "isCalculated": True, "expression": "count(distinct if(is_parent_live_enter = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "1课到课率", "isCalculated": True, "expression": "count(distinct if(is_unit1_attend = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "1课完课率", "isCalculated": True, "expression": "count(distinct if(is_unit1_finish = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "2课到课率", "isCalculated": True, "expression": "count(distinct if(is_unit2_attend = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "2课完课率", "isCalculated": True, "expression": "count(distinct if(is_unit2_finish = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "3课到课率", "isCalculated": True, "expression": "count(distinct if(is_unit3_attend = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "3课完课率", "isCalculated": True, "expression": "count(distinct if(is_unit3_finish = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "4课到课率", "isCalculated": True, "expression": "count(distinct if(is_unit4_attend = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "4课完课率", "isCalculated": True, "expression": "count(distinct if(is_unit4_finish = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "5课到课率", "isCalculated": True, "expression": "count(distinct if(is_unit5_attend = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "5课完课率", "isCalculated": True, "expression": "count(distinct if(is_unit5_finish = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "售卖场预约率", "isCalculated": True, "expression": "count(distinct if(is_seller_live_book = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "售卖场到播率", "isCalculated": True, "expression": "count(distinct if(is_seller_live_enter = 1, user_id, null)) / count(distinct user_id)"},
    {"column": "售卖场转化率", "isCalculated": True, "expression": "count(distinct if(is_seller_live_pay_order = 1, l1_renewal_order_no, null)) / count(distinct if(is_seller_live_enter = 1, user_id, null))"},
    {"column": "当期续报率", "isCalculated": True, "expression": "count(distinct if(is_inrnwal_period_renewal = 1, l1_renewal_order_no, null)) / count(distinct user_id)"},
    {"column": "累计续报率", "isCalculated": True, "expression": "count(distinct if(is_acc_renewal = 1, l1_renewal_order_no, null)) / count(distinct user_id)"},
]

KEY_METRICS = ["登录率", "加微率", "24h加微率", "准备课到课率", "1课到课率", "1课完课率",
               "家长会到播率", "当期续报率", "累计续报率", "售卖场转化率"]

BANXING_OPTIONS = [
    "SIWEI/PythonMorton/校园合作/常规学期",
    "SIWEI/PythonMorton/智配/智配高人效单独运营",
    "SIWEI/PythonMorton/9.9/电销召回",
    "SIWEI/PythonMorton/9.9/召回单独运营",
    "SIWEI/ScratchMorton/校园合作/常规学期",
    "SIWEI/ScratchMorton/智配/智配高人效单独运营",
    "SIWEI/ScratchMorton/9.9/电销召回",
    "SIWEI/ScratchMorton/9.9/召回单独运营",
    "KETE/C++Morton/智配/智配低人效单独运营",
    "KETE/C++Morton/智配/智配中人效单独运营",
    "KETE/C++Morton/BTC/涅槃-常规学期",
    "KETE/C++Morton/9.9/电销召回",
    "KETE/C++Morton/9.9/涅槃-直播单独运营",
    "KETE/C++Morton/9.9/思维直播转科特",
    "KETE/C++Morton/9.9/召回单独运营",
    "KETE/C++Morton/0元/涅槃-其它测试",
    "KETE/PythonMorton/9.9/硬件体验课",
    "KETE/PythonMorton/智配/智配中人效单独运营",
    "KETE/ScratchMorton/智配/智配低人效单独运营",
    "KETE/ScratchMorton/智配/智配中人效单独运营",
    "KETE/ScratchMorton/BTC/涅槃-常规学期",
    "KETE/ScratchMorton/9.9/硬件体验课",
    "KETE/ScratchMorton/9.9/思维直播转科特",
    "KETE/ScratchMorton/9.9/涅槃-直播单独运营",
    "KETE/ScratchMorton/0元/涅槃-其它测试",
]

TEAM_OPTIONS = ["蜀都", "9元", "0元"]
JIDI_OPTIONS = ["武汉组", "济南组", "石家庄组", "西安组", "郑州组", "长春班主任", "西安班主任", "班主任"]

# 大组 -> 小组 完整映射（从实际数据提取）
DAZU_XIAOZU = {
    "乐乐大组": ["云迹组","元宝组","嘉熠组","立夏组"],
    "何敏大组": ["方巍小组","王雪梅小组","肖敏小组"],
    "佳一大组": ["断夏组","昆宇组","麦丘组"],
    "冰露大组": ["天明组","子舟组","杉杉组","清昭组","紫东组","西西组","西诺组"],
    "凌霄大组": ["凌霄组","春风组"],
    "凯文大组": ["亦初组","星果组","气泡组","潘潘组","玉米组","风华组"],
    "刘昕迪大组": ["吴璠小组","胡杰铖小组"],
    "吕逸飞大组": ["吕逸飞小组","王陶真小组"],
    "周士超大组": ["徐小飞小组","杨东峽小组","蒋娜小组","雾都周士超小组"],
    "国庆大组": ["国庆组","夏侯组","瑾善组"],
    "大熊大组": ["南宸组","柏桐组","菠菜组","言言组","陈陈组"],
    "孙俊大组": ["侯新朕小组","全兴小组","廖林逸小组","李炳锋小组","谭海深小组"],
    "川柏大组": ["大江组","耀月组","雅南组","雅风组"],
    "年年大组": ["书书组","新兵营攸米组","新兵营爱思组","竹竹组"],
    "张靖昆大组": ["任渲霖小组","张靖昆小组","汪文剑小组","王勇力小组"],
    "徐荣新大组": ["宋俊波小组","李海元小组","钟俊杰小组"],
    "文泽富大组": ["文泽富小组"],
    "星都张玉林大组": ["星都张玉林小组"],
    "星都文鑫大组": ["星都文鑫小组"],
    "景裕大组": ["嘉禾新兵营","新兵营川页营","鹤南组"],
    "李营大组": ["任科旺小组","赵莉嘉小组"],
    "李雪大组": ["玫瑰组"],
    "枫焰大组": ["晚风组"],
    "沙尔克大组": ["明辉组","海盐组","百茂组","萍萍组","飞飞组"],
    "济南新兵营": ["新兵营小优组"],
    "玄晨大组": ["千喜组","吱吱组","新兵营夏满组","槿城组","波比组","糕糕组","肖北组"],
    "王倩楠大组": ["周翔小组","曹微微小组","王倩楠小组","陈秋来小组"],
    "王加每大组": ["王加每小组"],
    "王棋冉大组": ["刘俊小组","阎天生小组","黄杏紫小组","黎佳辉小组"],
    "白夜大组": ["白夜组","舒克组"],
    "盖宝大组": ["安一组","暖树组","池野组","海绵组","灿灿组","轻舟组"],
    "石涵曦大组": ["王洋小组","王诗豪小组","石涵曦小组","赵政小组"],
    "程程大组": ["明炬组"],
    "罗亚萍大组": ["罗亚萍小组"],
    "罗文静大组": ["罗文静小组"],
    "胖胖大组": ["见贤组"],
    "芯子大组": ["聚星组"],
    "蜀都刘一帆大组": ["蜀都刘一帆小组"],
    "蜀都周乙林大组": ["蜀都周乙林小组"],
    "蜀都姚晨曦大组": ["蜀都姚晨曦小组"],
    "蜀都王春燕新人大组": ["蜀都王春燕新人小组"],
    "蜀都邵春森大组": ["蜀都邵春森小组"],
    "西安0元新兵营": ["奕滔营","星辰营","暮辞营","苏叶营","豆丁营"],
    "许洋大组": ["星都朱程锦小组","星都许洋小组"],
    "谭凯大组": ["谭凯小组"],
    "郑州X组": ["姑苏组"],
    "郑州新兵营": ["新兵营慕容组","新兵营明启组"],
    "郭嘉乐大组": ["周渝淼小组","易学锋小组"],
    "锋刃攻坚组": ["明国组"],
    "长安锐锋": ["锐锋二组"],
    "长春新兵营": ["新兵营奥朗组"],
    "闵丹大组": ["闵丹小组"],
    "雾都梅阳杨大组": ["雾都梅阳杨小组"],
    "雾都符欢新人大组": ["雾都符欢新人小组"],
    "雾都胡朋大组": ["雾都胡朋小组"],
    "雾都马尧大组": ["雾都马尧小组"],
    "雾都黄李晨大组": ["雾都黄李晨小组"],
    "青水大组": ["哈雷组"],
    "魏辉园大组": ["刘汉小组"],
    "黄俞程大组": ["何林小组","徐国疆小组","章贤会小组"],
    "龚鑫宇大组": ["谢军小组","龚鑫宇小组"],
    "艾克丹·阿合麦江大组": ["吕发桥小组","孙慧妹小组","李雨芹小组"],
}


def build_body(term: str, banxing: str, teams: list,
               bu: str = "", jidi: str = "", dazu: str = "",
               xiaozu: str = "", huaming: str = "") -> dict:
    team_val = ",".join(f"'{t}'" for t in teams)
    filters = []
    if bu:
        filters.append({"displayName": "部", "name": "primary_dept_name", "type": "filter",
                        "value": [f"'{bu}'"], "sqlType": "VARCHAR", "operator": "in"})
    if jidi:
        filters.append({"displayName": "基地", "name": "senior_dept_name", "type": "filter",
                        "value": [f"'{jidi}'"], "sqlType": "VARCHAR", "operator": "in"})
    if dazu:
        filters.append({"displayName": "大组", "name": "junior_dept_name", "type": "filter",
                        "value": [f"'{dazu}'"], "sqlType": "VARCHAR", "operator": "in"})
    if xiaozu:
        xz_list = [f"'{x.strip()}'" for x in xiaozu.split(",") if x.strip()]
        filters.append({"displayName": "小组", "name": "frontline_dept_name", "type": "filter",
                        "value": xz_list, "sqlType": "VARCHAR", "operator": "in"})
    params = [
        {"name": "super_subject_type", "value": "'编程'"},
        {"name": "deadline_time", "value": f"'{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}'"},
        {"name": "analysis_dimension", "value": "business_team_tag_name"},
        {"name": "business_team_tag_name", "value": team_val},
        {"name": "term_issue_type", "value": f"'{term}'"},
        {"name": "operation_type_tag_name_concat", "value": f"'{banxing}'" if banxing else "'%'"},
    ]
    return {
        "aggregators": AGGREGATORS,
        "groups": ["combine_term_name_type", "operation_type_tag_name_concat", "business_team_tag_name"],
        "orders": [{"column": "combine_term_name_type", "direction": "desc"}],
        "limit": 10000, "cache": False, "expired": 300,
        "flush": False, "nativeQuery": False, "notGroupBy": False,
        "filters": filters, "params": params,
        "pageSize": 500, "pageNo": 1,
    }


def query_term(term: str, banxing: str, teams: list, cookie: str = "",
               bu="", jidi="", dazu="", xiaozu="", huaming="") -> dict | None:
    # 优先用临时 override（用户粘贴更新），其次用内置 token
    jwt_token = st.session_state.get("override_jwt") or HETAO_JWT

    headers = {
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
        "Origin": "https://data.corp.hetao101.com",
        "Referer": "https://data.corp.hetao101.com/dc-report-fe/project/6/portal/12/dashboard/3883",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    try:
        resp = requests.post(
            API_URL, params=API_PARAMS, headers=headers,
            cookies={"CURRENT_USER": jwt_token},
            json=build_body(term, banxing, teams, bu, jidi, dazu, xiaozu, huaming),
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        st.error(f"查询「{term}」失败：{e}")
        return None


def parse_response(raw: dict, term: str) -> dict | None:
    """从响应中提取指标，聚合为单行均值
    核桃平台格式：payload.columns (列名数组) + payload.rows (数据行数组)
    """
    try:
        payload = raw.get("payload", {})
        if not isinstance(payload, dict):
            return None

        # 提取列名
        columns_raw = payload.get("columns", [])
        col_names = [c["name"] if isinstance(c, dict) else str(c) for c in columns_raw]

        # 核桃平台数据行字段名是 resultList
        data_rows = payload.get("resultList", payload.get("rows", payload.get("data", [])))

        if not data_rows or not col_names:
            return None

        # 把每行从数组转成 dict
        rows = []
        for row in data_rows:
            if isinstance(row, dict):
                rows.append(row)
            elif isinstance(row, (list, tuple)):
                rows.append(dict(zip(col_names, row)))

        if not rows:
            return None

        if not rows:
            return None

        # 聚合所有行的数值指标（求均值）
        result = {"期次": term}
        numeric_cols = {k: [] for k in KEY_METRICS}

        for row in rows:
            if isinstance(row, dict):
                for metric in KEY_METRICS:
                    val = row.get(metric)
                    if val is not None:
                        try:
                            numeric_cols[metric].append(float(val))
                        except (ValueError, TypeError):
                            pass

        for metric, vals in numeric_cols.items():
            result[metric] = round(sum(vals) / len(vals), 4) if vals else None

        return result
    except Exception:
        return None


def pct(val) -> str:
    if val is None:
        return "—"
    return f"{val * 100:.1f}%"


def ai_conclusion(df: pd.DataFrame, banxing: str, target_term: str) -> str:
    client = OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")
    table_str = df.to_string(index=False)
    prompt = f"""你是核桃编程Python业务线负责人杨明清的数据分析助理。

以下是「{banxing}」班型过往期次的核心指标数据（比率均为小数，如0.65表示65%）：

{table_str}

明清即将接手「{target_term}」，请基于以上历史数据：
1. 指出各指标的趋势（上升/下降/平稳）
2. 点出2-3个最需要关注的薄弱指标，说明原因
3. 给出针对「{target_term}」的3条具体运营建议

要求：数据有依据、结论要具体、建议要可执行。"""

    resp = client.chat.completions.create(
        model="deepseek-chat",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content.strip()


def main():
    st.set_page_config(
        page_title="核桃编程 · Python业务线数据分析",
        page_icon="🌰",
        layout="wide",
    )

    # ── 品牌色注入 ──
    st.markdown("""
    <style>
    [data-testid="stAppViewContainer"] { background: #FAFAF8; }
    [data-testid="stSidebar"] { background: #1C1C1E; }
    [data-testid="stSidebar"] * { color: #E5E5E5 !important; }
    .hetao-header {
        display: flex; align-items: center; gap: 14px;
        padding: 16px 0 8px 0; border-bottom: 2px solid #F5A623;
        margin-bottom: 20px;
    }
    .hetao-logo {
        width: 40px; height: 40px; border-radius: 8px;
    }
    .hetao-title { font-size: 22px; font-weight: 700; color: #1C1C1E; }
    .hetao-sub { font-size: 13px; color: #888; margin-top: 2px; }
    .metric-card {
        background: white; border-radius: 10px; padding: 16px;
        border-left: 4px solid #F5A623; margin: 4px 0;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    </style>
    """, unsafe_allow_html=True)

    # ── 顶部 Logo ──
    st.markdown("""
    <div class="hetao-header">
        <img class="hetao-logo" src="https://official.htcdn-a.com/pc-official/favicon.ico" onerror="this.style.display='none'">
        <div>
            <div class="hetao-title">🌰 Python 业务线 · 期次数据分析</div>
            <div class="hetao-sub">核桃编程内部工具 · 选班型和期次，一键对比历史数据 · AI 自动出结论</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── 侧边栏 ──
    with st.sidebar:
        st.markdown("### 🌰 核桃编程")
        st.caption("Python 业务线数据分析工具 v1.0")
        st.divider()

        # Token 已内置，正常情况不需要操作
        import base64 as _b64, json as _json
        try:
            payload_b64 = HETAO_JWT.split(".")[1] + "=="
            exp_ts = _json.loads(_b64.b64decode(payload_b64))["exp"]
            from datetime import datetime as _dt
            exp_str = _dt.fromtimestamp(exp_ts).strftime("%m月%d日")
            st.success(f"✅ 已连接 · 有效至 {exp_str}")
        except Exception:
            st.success("✅ 已连接")

        with st.expander("🔑 Token 过期时点这里更新"):
            new_curl = st.text_area("粘贴新的 cURL", height=80,
                                     placeholder="从 Chrome DevTools 复制 cURL 粘贴",
                                     label_visibility="collapsed")
            if new_curl:
                import re as _re2
                raw2 = " ".join(new_curl.replace("\n"," ").replace("\r"," ").split())
                m2 = _re2.search(r'CURRENT_USER=([A-Za-z0-9_\-\.]+)', raw2)
                if m2:
                    st.session_state.override_jwt = m2.group(1)
                    st.success(f"临时 Token 已更新 ...{m2.group(1)[-10:]}")
                    st.info("如需永久生效，请告诉阿满，我帮你写入代码")
            if st.button("🔬 测试连接", use_container_width=True):
                result = query_term("2026春10期", BANXING_OPTIONS[0], ["蜀都", "9元", "0元"])
                st.success("连接正常 ✅") if result else st.error("连接失败，Token 可能已过期")

        st.divider()
        st.markdown("**📖 使用说明**")
        st.markdown("1. 展开登录凭证，粘贴 cURL")
        st.markdown("2. 选班型 + 填历史期次")
        st.markdown("3. 点「开始查询」")
        st.markdown("4. 看数据对比 + AI 结论")
        st.divider()
        st.caption("每 7 天更新一次登录凭证")

    # ── 查询模式选择 ──
    mode = st.radio(
        "查询模式",
        ["📈 历史趋势", "🆚 大盘对比", "🏆 团队PK"],
        horizontal=True,
        help="历史趋势：看某团队/大组过往N期变化 | 大盘对比：当期我的团队 vs 全业务线均值 | 团队PK：多个大组同期横向排名"
    )
    st.divider()

    col1, col2 = st.columns([1, 1])

    with col1:
        # ── 公共配置 ──
        banxing = st.selectbox("班型", BANXING_OPTIONS)
        teams = st.multiselect("承接团队", TEAM_OPTIONS, default=TEAM_OPTIONS)

        # 大组级联下拉
        dazu_list = ["（不限）"] + sorted(DAZU_XIAOZU.keys())
        sel_dazu = st.selectbox("大组", dazu_list)
        if sel_dazu != "（不限）":
            xiaozu_opts = ["（不限）"] + DAZU_XIAOZU.get(sel_dazu, [])
            sel_xiaozu = st.selectbox("小组", xiaozu_opts)
        else:
            sel_xiaozu = "（不限）"

        filter_dazu = "" if sel_dazu == "（不限）" else sel_dazu
        filter_xiaozu = "" if sel_xiaozu == "（不限）" else sel_xiaozu
        filter_bu = filter_jidi = filter_huaming = ""

        metrics_selected = st.multiselect(
            "关注指标",
            KEY_METRICS,
            default=["登录率", "加微率", "准备课到课率", "1课到课率", "当期续报率", "累计续报率"],
        )

        # ── 模式专属配置 ──
        if mode == "📈 历史趋势":
            st.markdown("**历史期次**（从旧到新）")
            num_hist = st.number_input("期次数量", min_value=1, max_value=6, value=3)
            hist_terms = []
            for i in range(int(num_hist)):
                t = st.text_input(f"期次 {i+1}", placeholder="如：2026春08期", key=f"hist_{i}")
                if t: hist_terms.append(t.strip())
            target_term = st.text_input("目标期次（可选）", placeholder="如：2026暑01期")
            pk_dazu_list = []

        elif mode == "🆚 大盘对比":
            curr_term = st.text_input("当前期次", placeholder="如：2026春10期", value="2026春10期")
            hist_terms = [curr_term] if curr_term else []
            target_term = ""
            pk_dazu_list = []
            st.info("将查询：①你的团队数据  ②全业务线均值（大盘）\n对比你的团队在大盘中的位置")

        elif mode == "🏆 团队PK":
            pk_term = st.text_input("对比期次", placeholder="如：2026春10期", value="2026春10期")
            st.markdown("**选择参与PK的大组**（可多选）")
            pk_dazu_list = st.multiselect(
                "对比大组", sorted(DAZU_XIAOZU.keys()),
                default=["王棋冉大组", "李雪大组", "孙俊大组"] if all(
                    k in DAZU_XIAOZU for k in ["王棋冉大组","李雪大组","孙俊大组"]) else []
            )
            hist_terms = [pk_term] if pk_term else []
            target_term = ""

    with col2:
        st.subheader("查询结果")
        run = st.button("🚀 开始查询", type="primary", use_container_width=True)

        if run:
            if not hist_terms:
                st.error("请填写期次")
            elif mode == "🏆 团队PK" and len(pk_dazu_list) < 2:
                st.error("团队PK请至少选择2个大组")
            else:
                progress = st.progress(0)
                results = []

                if mode == "📈 历史趋势":
                    all_terms = hist_terms + ([target_term] if target_term else [])
                    for idx, term in enumerate(all_terms):
                        st.caption(f"查询中：{term}...")
                        raw = query_term(term, banxing, teams, dazu=filter_dazu, xiaozu=filter_xiaozu)
                        if raw:
                            parsed = parse_response(raw, term)
                            if parsed: results.append(parsed)
                            else:
                                st.warning(f"「{term}」无数据")
                                with st.expander(f"「{term}」原始返回"): st.json(raw)
                        progress.progress((idx+1)/len(all_terms))

                elif mode == "🆚 大盘对比":
                    term = hist_terms[0]
                    # 查团队数据
                    st.caption(f"查询团队数据：{term}...")
                    raw_team = query_term(term, banxing, teams, dazu=filter_dazu, xiaozu=filter_xiaozu)
                    parsed_team = parse_response(raw_team, f"{sel_dazu or '我的团队'}") if raw_team else None
                    # 查大盘（不限团队/大组）
                    st.caption(f"查询大盘数据...")
                    raw_all = query_term(term, banxing, TEAM_OPTIONS)
                    parsed_all = parse_response(raw_all, "大盘均值") if raw_all else None
                    progress.progress(1.0)
                    if parsed_team: results.append(parsed_team)
                    if parsed_all: results.append(parsed_all)

                elif mode == "🏆 团队PK":
                    term = hist_terms[0]
                    for idx, dz in enumerate(pk_dazu_list):
                        st.caption(f"查询：{dz}...")
                        raw = query_term(term, banxing, teams, dazu=dz)
                        if raw:
                            parsed = parse_response(raw, dz)
                            if parsed: results.append(parsed)
                        progress.progress((idx+1)/len(pk_dazu_list))

                progress.empty()
                if results:
                    df = pd.DataFrame(results).set_index("期次")
                    st.session_state.result_df = df
                    st.session_state.target_term = target_term
                    st.session_state.banxing = banxing
                    st.session_state.query_mode = mode
                    st.success(f"查询完成，共 {len(results)} 组数据")
                else:
                    st.error("未返回数据，请检查期次名称或班型")

    # ── 展示结果 ──
    if getattr(st.session_state, "result_df", None) is not None:
        df = st.session_state.result_df
        st.divider()

        tab_table, tab_chart, tab_ai = st.tabs(["📋 对比表格", "📈 趋势图", "🤖 AI 结论"])

        with tab_table:
            display_cols = [c for c in metrics_selected if c in df.columns]
            disp_df = df[display_cols].copy()

            # 格式化为百分比
            fmt_df = disp_df.map(lambda x: pct(x) if isinstance(x, float) else x)
            st.dataframe(fmt_df, use_container_width=True)

            # 高亮最高值
            st.caption("绿色=该指标最高期次")
            styled = disp_df.style.highlight_max(axis=0, color="#d4edda")
            st.dataframe(styled, use_container_width=True)

        with tab_chart:
            display_cols = [c for c in metrics_selected if c in df.columns]
            for metric in display_cols:
                if metric in df.columns:
                    chart_data = (df[metric].dropna() * 100).rename(metric)
                    st.markdown(f"**{metric}**")
                    st.line_chart(chart_data)

        with tab_ai:
            if st.button("🤖 生成 AI 分析结论", type="primary", use_container_width=True):
                display_cols = [c for c in metrics_selected if c in df.columns]
                with st.spinner("AI 分析中..."):
                    conclusion = ai_conclusion(
                        df[display_cols],
                        st.session_state.banxing,
                        st.session_state.target_term or "下一期",
                    )
                st.session_state.conclusion = conclusion

            if getattr(st.session_state, "conclusion", None):
                st.markdown(st.session_state.conclusion)


if __name__ == "__main__":
    main()

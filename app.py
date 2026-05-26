import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# 1. 網頁基本設定與初始化狀態
st.set_page_config(page_title="台股進階專業看盤終端", layout="wide")
st.title("🖥️ 台股進階專業看盤終端")

# 初始化自選股與資產欄位數據
if "lists" not in st.session_state:
    st.session_state.lists = {
        "我的庫存": ["2330", "2454", "2256"],
        "觀察清單": ["2317", "3673", "2603"]
    }
if "custom_names" not in st.session_state:
    st.session_state.custom_names = {
        "2330": "台積電", "2317": "鴻海", "2454": "聯發科", 
        "3673": "TPK-KY", "2603": "長榮", "2256": "歐特明",
        "4573": "弘塑", "7853": "心悅"
    }
if "current_list" not in st.session_state:
    st.session_state.current_list = "我的庫存"

# 儲存每檔股票的專業帳本細節 (對應 image_6227a2.png 的欄位)
if "stock_ledger" not in st.session_state:
    st.session_state.stock_ledger = {
        "2330": {"type": "台股現股", "cost": 500000.0, "units": 1000, "dividend": 15000, "date": "2024-01-15", "memo": "核心資產長期持有"},
        "2454": {"type": "台股現股", "cost": 800000.0, "units": 500, "dividend": 20000, "date": "2024-03-20", "memo": "波段操作"},
        "2256": {"type": "興櫃股票", "cost": 50000.0, "units": 1000, "dividend": 0, "date": "2025-05-10", "memo": "潛力新星"}
    }

# 2. 自動偵測市場與抓取名稱函數
@st.cache_data(ttl=600)
def get_market_and_backup_name(code):
    code = code.strip()
    for suffix, market_name in {".TW": "上市", ".TWO": "上櫃/興櫃"}.items():
        ticker_code = f"{code}{suffix}"
        try:
            ticker = yf.Ticker(ticker_code)
            test_df = ticker.history(period="5d")
            if not test_df.empty:
                return ticker_code, market_name
        except:
            continue
    return None, None

def get_stock_display_name(code):
    return st.session_state.custom_names.get(code, f"台股 {code}")

# 3. 側邊欄：管理控制台
st.sidebar.header("⚙️ 終端管理控制台")
list_names = list(st.session_state.lists.keys())
selected_list = st.sidebar.selectbox("選擇自選清單", list_names, index=list_names.index(st.session_state.current_list))
st.session_state.current_list = selected_list

# 修改目前清單名稱
new_list_name = st.sidebar.text_input("修改目前清單名稱", value=selected_list)
if st.sidebar.button("確認修改清單名稱"):
    if new_list_name and new_list_name != selected_list:
        if new_list_name in st.session_state.lists:
            st.sidebar.error("❌ 已有相同名稱的清單！")
        else:
            st.session_state.lists[new_list_name] = st.session_state.lists.pop(selected_list)
            st.session_state.current_list = new_list_name
            st.rerun()

st.sidebar.markdown("---")
add_new_list = st.sidebar.text_input("➕ 新增自訂清單名稱", placeholder="例如：半導體")
if st.sidebar.button("確認新增清單"):
    if add_new_list:
        if add_new_list in st.session_state.lists:
            st.sidebar.error("❌ 清單名稱已存在！")
        else:
            st.session_state.lists[add_new_list] = []
            st.session_state.current_list = add_new_list
            st.rerun()

st.sidebar.markdown("---")
st.sidebar.subheader(f"✍️ 編輯【{st.session_state.current_list}】內的股票")

# 新增股票到清單
stock_to_add = st.sidebar.text_input("輸入股票代號加入此清單", placeholder="例如：2330")
if st.sidebar.button("加入清單"):
    if stock_to_add:
        if stock_to_add in st.session_state.lists[st.session_state.current_list]:
            st.sidebar.warning("⚠️ 該股票已在清單中")
        else:
            full_code, _ = get_market_and_backup_name(stock_to_add)
            if full_code:
                st.session_state.lists[st.session_state.current_list].append(stock_to_add)
                st.rerun()
            else:
                st.sidebar.error("❌ 找不到該股票代號")

# 移除股票
if st.session_state.lists[st.session_state.current_list]:
    stock_to_remove = st.sidebar.selectbox("選擇要移除的股票", st.session_state.lists[st.session_state.current_list], format_func=lambda x: f"{x} - {get_stock_display_name(x)}")
    if st.sidebar.button("❌ 從清單移除選中股票"):
        st.session_state.lists[st.session_state.current_list].remove(stock_to_remove)
        st.rerun()

# 自訂股票中文名稱功能
st.sidebar.markdown("---")
st.sidebar.subheader("✏️ 自訂股票中文名稱")
all_active_stocks = sorted(list(set([s for sublist in st.session_state.lists.values() for s in sublist])))
if all_active_stocks:
    name_edit_code = st.sidebar.selectbox("選擇要改名的代號", all_active_stocks)
    current_display_name = get_stock_display_name(name_edit_code)
    new_stock_title = st.sidebar.text_input("輸入新的中文名稱", value=current_display_name)
    if st.sidebar.button("💾 儲存全新名稱"):
        if new_stock_title:
            st.session_state.custom_names[name_edit_code] = new_stock_title.strip()
            st.rerun()

# 4. 主畫面：行情快照 (全面升級為 image_6227a2.png 專業記帳表格格式)
current_stocks = st.session_state.lists[st.session_state.current_list]
st.subheader(f"📂 目前檢視清單：{st.session_state.current_list} (共 {len(current_stocks)} 檔)")

if not current_stocks:
    st.info("💡 目前清單內沒有股票，請使用左側欄新增股票！")
else:
    stock_detail_list = []
    summary_dict = {}
    
    # 預先抓取最新股價以進行金額加總與資金占比計算
    total_current_value = 0.0
    valid_prices = {}
    
    for code in current_stocks:
        full_code, _ = get_market_and_backup_name(code)
        if full_code:
            ticker = yf.Ticker(full_code)
            df_brief = ticker.history(period="5d")
            if not df_brief.empty:
                if isinstance(df_brief.columns, pd.MultiIndex):
                    df_brief.columns = df_brief.columns.get_level_values(0)
                df_brief = df_brief.dropna(subset=['Close'])
                if len(df_brief) > 0:
                    close_now = float(df_brief['Close'].iloc[-1])
                    valid_prices[code] = close_now
                    # 計算總現值
                    ledger = st.session_state.stock_ledger.get(code, {"units": 0})
                    total_current_value += (close_now * ledger["units"])

    # 建立對齊 image_6227a2.png 格式的資料表
    summary_data = []
    for idx, code in enumerate(current_stocks):
        if code in valid_prices:
            name = get_stock_display_name(code)
            stock_detail_list.append(f"{code} - {name}")
            
            # 讀取或初始化基本帳本數據
            ledger = st.session_state.stock_ledger.get(code, {
                "type": "未分類", "cost": 0.0, "units": 0, "dividend": 0, "date": "-", "memo": "-"
            })
            
            close_now = valid_prices[code]
            cost = ledger["cost"]
            units = ledger["units"]
            dividend = ledger["dividend"]
            
            # 計算公式
            avg_cost = (cost / units) if units > 0 else 0.0
            current_value = close_now * units
            profit = current_value - cost
            weight = (current_value / total_current_value * 100) if total_current_value > 0 else 0.0
            
            # 含息報酬率 = ((現值 + 累積配息 - 購入成本) / 購入成本) * 100%
            roi = (((current_value + dividend) - cost) / cost * 100) if cost > 0 else 0.0
            
            summary_data.append({
                "股票類型": ledger["type"],
                "編號": code,
                "項目": name,
                "資金占比": f"{weight:.2f}%" if units > 0 else "0.00%",
                "購入成本": f"{cost:,.0f}" if cost > 0 else "0",
                "庫存單位": f"{units:,}" if units > 0 else "0",
                "平均成本": f"{avg_cost:,.2f}" if avg_cost > 0 else "0.00",
                "即時成交價(自動更新)": f"{close_now:.2f}",
                "損益": f"{profit:+,.0f}" if units > 0 else "0",
                "累積配息": f"{dividend:,.0f}" if dividend > 0 else "0",
                "現值 NT": f"{current_value:,.0f}" if units > 0 else "0",
                "含息報酬率": f"{roi:+.2f}%" if cost > 0 else "0.00%",
                "申購日期": ledger["date"],
                "備註": ledger["memo"]
            })
            
    if summary_data:
        st.markdown("### 📋 投資組合綜合資產帳本 (對齊經典記帳格式)")
        st.dataframe(pd.DataFrame(summary_data), use_container_width=True, hide_index=True)
        
    st.markdown("---")
    
    # 📝 互動式：填寫/修改股票庫存資產資料
    with st.expander("📝 點擊展開：填寫/修改股票庫存資產資料"):
        st.markdown("在這裡輸入您的個人購入數據，上方的資產帳本會**即時自動連動計算**！")
        edit_col1, edit_col2, edit_col3 = st.columns(3)
        edit_code = edit_col1.selectbox("選擇要編輯數據的股票", current_stocks, format_func=lambda x: f"{x} - {get_stock_display_name(x)}")
        
        current_led = st.session_state.stock_ledger.get(edit_code, {"type": "台股現股", "cost": 0.0, "units": 0, "dividend": 0, "date": "2026-01-01", "memo": ""})
        
        inp_type = edit_col1.text_input("股票類型", value=current_led["type"])
        inp_cost = edit_col2.number_input("購入成本 (總金額)", value=float(current_led["cost"]), step=1000.0)
        inp_units = edit_col2.number_input("庫存單位 (股數)", value=int(current_led["units"]), step=100)
        inp_div = edit_col3.number_input("累積配息 (金額)", value=int(current_led["dividend"]), step=100)
        inp_date = edit_col3.text_input("申購日期", value=current_led["date"])
        inp_memo = st.text_input("備註說明", value=current_led["memo"])
        
        if st.button("💾 儲存帳本數據並更新表格"):
            st.session_state.stock_ledger[edit_code] = {
                "type": inp_type,
                "cost": inp_cost,
                "units": inp_units,
                "dividend": inp_div,
                "date": inp_date,
                "memo": inp_memo
            }
            st.toast("✅ 數據更新成功！上方帳本已同步連動公式。")
            st.rerun()

    st.markdown("---")
    
    # 5. 技術圖表分析
    st.markdown("### 📈 個股深度技術圖表分析")
    selected_detail = st.selectbox("選擇一檔股票解鎖圖表", stock_detail_list)
    
    if selected_detail:
        chosen_code = selected_detail.split(" - ")[0]
        chosen_full_code, _ = get_market_and_backup_name(chosen_code)
        chosen_name = get_stock_display_name(chosen_code)
        
        col_period, col_range = st.columns([2, 3])
        k_period = col_period.radio("📅 K線週期", ["日K", "周K", "月K"], horizontal=True)
        time_range = col_range.radio("⏳ 時間範圍", ["3個月", "6個月", "12個月"], index=0, horizontal=True)
        
        st.markdown("**🛠️ 主圖技術指標疊加**")
        col_v_chk, col_ma_chk = st.columns([2, 5])
        show_vegas = col_v_chk.checkbox("👁️ 顯示 Vegas 雙通道", value=True)
        selected_mas = col_ma_chk.multiselect(
            "📈 疊加傳統移動平均線 (MA)", 
            options=["5MA", "10MA", "20MA", "60MA", "120MA", "240MA"],
            default=["20MA"] if not show_vegas else []
        )
        
        st.write("")
        sub_indicator = st.radio(
            "📊 下方技術指標切換", 
            ["成交量 (Volume)", "KDJ 指標", "MACD 指標", "BIAS 乖離率 (5日/20日)"], 
            horizontal=True
        )
        
        range_map = {"3個月": 90, "6個月": 180, "12個月": 365}
        display_days = range_map[time_range]
        
        period_map = {"日K": "1d", "周K": "1wk", "月K": "1mo"}
        interval = period_map[k_period]
        
        start_d = datetime.today() - timedelta(days=display_days + 730)
        end_d = datetime.today()
        
        df = yf.download(chosen_full_code, start=start_d, end=end_d, interval=interval)
        
        if not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # 強制切除 yfinance 自帶的時區資訊，精確顯像
            df.index = df.index.tz_localize(None)
            df = df.dropna(subset=['Close', 'Open', 'High', 'Low'])
            
            # 計算 Vegas 雙通道 EMA
            df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
            df['EMA_14'] = df['Close'].ewm(span=14, adjust=False).mean()
            df['EMA_144'] = df['Close'].ewm(span=144, adjust=False).mean()
            df['EMA_169'] = df['Close'].ewm(span=169, adjust=False).mean()
            
            # 計算基礎均線與 5、20 乖離率
            df['MA_5_base'] = df['Close'].rolling(window=5).mean()
            df['MA_20_base'] = df['Close'].rolling(window=20).mean()
            df['BIAS_5'] = ((df['Close'] - df['MA_5_base']) / df['MA_5_base']) * 100
            df['BIAS_20'] = ((df['Close'] - df['MA_20_base']) / df['MA_20_base']) * 100
            
            # KDJ
            low_list = df['Low'].rolling(9, min_periods=9).min()
            high_list = df['High'].rolling(9, min_periods=9).max()
            rsv = (df['Close'] - low_list) / (high_list - low_list) * 100
            df['K'] = rsv.ewm(com=2).mean()
            df['D'] = df['K'].ewm(com=2).mean()
            df['J'] = 3 * df['K'] - 2 * df['D']
            
            # MACD
            df['EMA_12_macd'] = df['Close'].ewm(span=12, adjust=False).mean()
            df['EMA_26_macd'] = df['Close'].ewm(span=26, adjust=False).mean()
            df['DIF'] = df['EMA_12_macd'] - df['EMA_26_macd']
            df['DEA'] = df['DIF'].ewm(span=9, adjust=False).mean()
            df['MACD_hist'] = (df['DIF'] - df['DEA']) * 2
            
            # 依據選單動態計算傳統 MA 均線
            ma_param_map = {"5MA": 5, "10MA": 10, "20MA": 20, "60MA": 60, "120MA": 120, "240MA": 240}
            ma_color_map = {"5MA": "#ffeaa7", "10MA": "#fd79a8", "20MA": "#74b9ff", "60MA": "#a29bfe", "120MA": "#e84393", "240MA": "#2ecc71"}
            for ma_label in selected_mas:
                window = ma_param_map[ma_label]
                df[ma_label] = df['Close'].rolling(window=window).mean()
            
            # 依週期截取畫面數據點
            if k_period == "日K":
                points_to_keep = int(display_days)
            elif k_period == "周K":
                points_to_keep = int(display_days / 7)
            else: 
                points_to_keep = int(display_days / 30)
                
            df_chart = df.tail(max(points_to_keep, 30))
            
            # 即時市況摘要指標卡
            st.markdown("#### 🎯 當前個股即時市況摘要")
            latest_price = float(df['Close'].iloc[-1])
            prev_price = float(df['Close'].iloc[-2])
            price_change = latest_price - prev_price
            pct_change = (price_change / prev_price) * 100
            
            col1, col2, col3 = st.columns(3)
            col1.metric(label="最新收盤價", value=f"{latest_price:.2f} 元")
            col2.metric(label="漲跌", value=f"{price_change:+.2f} 元", delta=f"{pct_change:+.2f}%")
            col3.metric(label="當日成交量", value=f"{df['Volume'].iloc[-1]:,}")
            st.write("")

            # 建立子圖表
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.72, 0.28])
            
            theme_bg = "#0c0d14"       
            theme_grid = "#1e2030"     
            color_up = "#f23645"       
            color_down = "#089981"     

            hover_text_k = [
                f"<b>📅 日期</b>: {date.strftime('%Y-%m-%d')}<br>"
                f"<b>📈 開盤價</b>: {o:.2f}<br>"
                f"<b>🔥 最高價</b>: {h:.2f}<br>"
                f"<b>💧 最低價</b>: {l:.2f}<br>"
                f"<b>🏁 收盤價</b>: {c:.2f}<br>"
                f"<b>📊 成交量</b>: {v:,.0f}"
                for date, o, h, l, c, v in zip(df_chart.index, df_chart['Open'], df_chart['High'], df_chart['Low'], df_chart['Close'], df_chart['Volume'])
            ]

            # 📊 主圖 (Row 1)
            fig.add_trace(go.Candlestick(
                x=df_chart.index, open=df_chart['Open'], high=df_chart['High'], low=df_chart['Low'], close=df_chart['Close'],
                name='K線', increasing_line_color=color_up, increasing_fillcolor=color_up,
                decreasing_line_color=color_down, decreasing_fillcolor=color_down,
                text=hover_text_k, hoverinfo="text"         
            ), row=1, col=1)
            
            if show_vegas:
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['EMA_12'], mode='lines', name='Vegas 快 (12)', line=dict(color='#ff7675', width=1.5), hovertemplate="Vegas 快(12): %{y:.2f}"), row=1, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['EMA_14'], mode='lines', name='EMA 14', line=dict(color='#ff7675', width=1, dash='dot'), hovertemplate="EMA 14: %{y:.2f}"), row=1, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['EMA_144'], mode='lines', name='Vegas 慢 (144)', line=dict(color='#00cec9', width=2), hovertemplate="Vegas 慢(144): %{y:.2f}"), row=1, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['EMA_169'], mode='lines', name='EMA 169', line=dict(color='#0984e3', width=1.5), hovertemplate="EMA 169: %{y:.2f}"), row=1, col=1)
            
            for ma_label in selected_mas:
                fig.add_trace(go.Scatter(
                    x=df_chart.index, y=df_chart[ma_label], mode='lines', 
                    name=ma_label, line=dict(color=ma_color_map[ma_label], width=1.5),
                    hovertemplate=f"{ma_label}: %{{y:.2f}}"
                ), row=1, col=1)
            
            fig.add_hline(y=latest_price, line_dash="dash", line_color=color_up if latest_price >= df_chart['Open'].iloc[-1] else color_down, opacity=0.3, row=1, col=1)

            # 📊 副圖 (Row 2)
            if "成交量" in sub_indicator:
                vol_colors = [color_up if c >= o else color_down for o, c in zip(df_chart['Open'], df_chart['Close'])]
                fig.add_trace(go.Bar(x=df_chart.index, y=df_chart['Volume'], name='成交量', marker_color=vol_colors, hovertemplate="成交量: %{y:,.0f}"), row=2, col=1)
            
            elif "KDJ" in sub_indicator:
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['K'], mode='lines', name='K線', line=dict(color='#74b9ff', width=1.5), hovertemplate="K: %{y:.2f}"), row=2, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['D'], mode='lines', name='D線', line=dict(color='#fab1a0', width=1.5), hovertemplate="D: %{y:.2f}"), row=2, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['J'], mode='lines', name='J線', line=dict(color='#fd79a8', width=1.2), hovertemplate="J: %{y:.2f}"), row=2, col=1)
                fig.add_hline(y=80, line_dash="dash", line_color="#ff7675", opacity=0.3, row=2, col=1)
                fig.add_hline(y=20, line_dash="dash", line_color="#55efc4", opacity=0.3, row=2, col=1)
                fig.update_yaxes(title_text="KDJ", row=2, col=1)
                
            elif "MACD" in sub_indicator:
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['DIF'], mode='lines', name='DIF', line=dict(color='#a29bfe'), hovertemplate="DIF: %{y:.2f}"), row=2, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['DEA'], mode='lines', name='DEA', line=dict(color='#ffeaa7'), hovertemplate="DEA: %{y:.2f}"), row=2, col=1)
                hist_colors = [color_up if val >= 0 else color_down for val in df_chart['MACD_hist']]
                fig.add_trace(go.Bar(x=df_chart.index, y=df_chart['MACD_hist'], name='MACD柱', marker_color=hist_colors, hovertemplate="MACD柱: %{y:.2f}"), row=2, col=1)
                
            elif "BIAS" in sub_indicator:
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['BIAS_5'], mode='lines', name='5日乖離率', line=dict(color='#55efc4', width=1.5), hovertemplate="5日乖離率: %{y:.2f}%"), row=2, col=1)
                fig.add_trace(go.Scatter(x=df_chart.index, y=df_chart['BIAS_20'], mode='lines', name='20日乖離率', line=dict(color='#ffeaa7', width=1.5), hovertemplate="20日乖離率: %{y:.2f}%"), row=2, col=1)
                fig.add_hline(y=0, line_dash="solid", line_color="#ffffff", opacity=0.3, row=2, col=1)
                fig.update_yaxes(title_text="BIAS (%)", ticksuffix="%", row=2, col=1)

            # 佈局配置
            fig.update_layout(
                title=dict(text=f"📊 {chosen_name} ({chosen_code}) 進階技術看盤終端", font=dict(color='#ffffff', size=18)),
                paper_bgcolor=theme_bg, plot_bgcolor=theme_bg,
                legend=dict(font=dict(color='#b2bec3'), bgcolor='rgba(0,0,0,0)'),
                xaxis_rangeslider_visible=False,
                hovermode="x unified",
                hoverlabel=dict(bgcolor="#161822", bordercolor="#363a4e", font=dict(size=16, color="#ffffff")),
                autosize=True, 
                height=750, 
                margin=dict(l=30, r=60, t=50, b=30),
                dragmode="pan" 
            )
            fig.update_xaxes(gridcolor=theme_grid, tickfont=dict(color='#b2bec3'), rangebreaks=[dict(bounds=["sat", "mon"])])
            fig.update_yaxes(gridcolor=theme_grid, tickfont=dict(color='#b2bec3'), side="right")
            
            st.plotly_chart(fig, use_container_width=True, config={'responsive': True, 'scrollZoom': True, 'displayModeBar': True})
            
        else:
            st.error("❌ 無法取得該股票的歷史K線資料")
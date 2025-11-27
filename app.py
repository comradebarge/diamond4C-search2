import streamlit as st
import pandas as pd

# ---------------------------------------------------------
# 設定：簡易パスワード（ここを変更してください）
# ---------------------------------------------------------
PASSWORD = "dia" 

# ---------------------------------------------------------
# データ加工関数
# ---------------------------------------------------------
@st.cache_data
def process_data(uploaded_file):
    try:
        df = pd.read_csv(uploaded_file)
    except Exception as e:
        return None, f"読み込みエラー: {e}"

    # 1. データクリーニング（石目が数値変換できない行を除外）
    df = df[pd.to_numeric(df['石目'], errors='coerce').notna()].copy()

    # 2. 数値変換
    def clean_currency(x):
        if isinstance(x, str):
            val = x.replace(',', '').replace('"', '').strip()
            return float(val) if val else 0
        return x

    # 列名チェック（エラー回避）
    required_cols = ['石目', 'ガイ単価', '金額', 'グレード']
    if not all(col in df.columns for col in required_cols):
        return None, "CSVの形式が違います。必要な列（石目, ガイ単価, 金額, グレード）が含まれていません。"

    df['ガイ単価'] = df['ガイ単価'].apply(clean_currency)
    df['金額'] = df['金額'].apply(clean_currency)
    df['石目'] = pd.to_numeric(df['石目'])

    # 3. グレード分解
    def parse_grade(grade_str):
        if not isinstance(grade_str, str):
            return pd.Series([None, None, None])
        parts = grade_str.split('-')
        if len(parts) >= 3:
            details = parts[-1]
            clarity = parts[-2]
            color = "-".join(parts[:-2])
            
            if '/' in details:
                cut_shape = details.split('/')[0].strip()
            else:
                cut_shape = details.split()[0].strip()
            return pd.Series([color, clarity, cut_shape])
        return pd.Series([None, None, None])

    df[['Color', 'Clarity', 'Cut_Shape']] = df['グレード'].apply(parse_grade)
    
    return df, None

# ---------------------------------------------------------
# メイン処理
# ---------------------------------------------------------
st.set_page_config(page_title="ダイヤ落札検索", layout="wide")

# 1. ログイン処理（簡易）
if 'auth' not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    st.title("🔒 ログイン")
    pwd = st.text_input("パスワードを入力してください", type="password")
    if st.button("ログイン"):
        if pwd == PASSWORD:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("パスワードが違います")
    st.stop()

# 2. アプリ本編
st.title('💎 ダイヤモンド落札価格検索 (Web版)')

# サイドバー：ファイルアップロード
st.sidebar.header("データの準備")
uploaded_file = st.sidebar.file_uploader("CSVファイルをアップロードしてください", type=['csv'])

if uploaded_file is None:
    st.info("👈 左側のメニューから CSVファイル をアップロードすると検索が始まります。")
    st.stop()

# データ読み込み
df, error_msg = process_data(uploaded_file)

if error_msg:
    st.error(error_msg)
    st.stop()

# --- 検索条件 ---
st.sidebar.header('検索条件 (4C)')

# カラット
min_carat = float(df['石目'].min())
max_carat = float(df['石目'].max())
carat_range = st.sidebar.slider('Carat (石目)', min_carat, max_carat, (min_carat, max_carat))

# カラー
colors = ['指定なし'] + sorted(df['Color'].dropna().astype(str).unique().tolist())
selected_color = st.sidebar.selectbox('Color (カラー)', colors)

# クラリティ
clarities = ['指定なし'] + sorted(df['Clarity'].dropna().astype(str).unique().tolist())
selected_clarity = st.sidebar.selectbox('Clarity (クラリティ)', clarities)

# カット
cuts = ['指定なし'] + sorted(df['Cut_Shape'].dropna().astype(str).unique().tolist())
selected_cut = st.sidebar.selectbox('Cut/Shape (カット・形状)', cuts)

# --- フィルタリング ---
filtered_df = df[
    (df['石目'] >= carat_range[0]) & 
    (df['石目'] <= carat_range[1])
]
if selected_color != '指定なし':
    filtered_df = filtered_df[filtered_df['Color'] == selected_color]
if selected_clarity != '指定なし':
    filtered_df = filtered_df[filtered_df['Clarity'] == selected_clarity]
if selected_cut != '指定なし':
    filtered_df = filtered_df[filtered_df['Cut_Shape'] == selected_cut]

# --- 結果表示 ---
st.subheader(f'検索結果: {len(filtered_df)} 件')

if not filtered_df.empty:
    st.dataframe(filtered_df[['石目', 'Color', 'Clarity', 'Cut_Shape', 'ガイ単価', '金額']].style.format({
        '石目': '{:.3f}', 'ガイ単価': '{:,.0f}', '金額': '{:,.0f}'
    }), use_container_width=True)
    
    st.write("---")
    c1, c2, c3 = st.columns(3)
    c1.metric("平均ガイ単価", f"{filtered_df['ガイ単価'].mean():,.0f} 円")
    c2.metric("最高ガイ単価", f"{filtered_df['ガイ単価'].max():,.0f} 円")
    c3.metric("最安ガイ単価", f"{filtered_df['ガイ単価'].min():,.0f} 円")
else:
    st.warning('条件に一致するデータなし')
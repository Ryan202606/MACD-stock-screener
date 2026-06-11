"""
行业ETF选股策略
条件1: 最近7天内出现MACD水下金叉
条件2: 金叉前7天 ~ 金叉后10天内出现3天逃逸法则
条件3: 最新价 > 200日均线

筛选A股主要行业ETF，判断行业板块的技术面底部信号
数据源: 新浪接口
"""

import pandas as pd
from datetime import datetime
import requests
import json
import time
import warnings
warnings.filterwarnings('ignore')

# =============================================================================
# 行业ETF列表（A股主要行业ETF，流动性好）
# =============================================================================

INDUSTRY_ETFS = [
    # 能源/资源
    {"code": "159945", "name": "能源ETF", "sector": "石油能源"},
    {"code": "512400", "name": "有色金属ETF", "sector": "有色金属"},
    {"code": "159930", "name": "能源ETF基金", "sector": "石油能源"},
    {"code": "515220", "name": "煤炭ETF", "sector": "煤炭"},
    {"code": "515210", "name": "钢铁ETF", "sector": "钢铁"},

    # 消费
    {"code": "515170", "name": "食品饮料ETF", "sector": "食品饮料"},
    {"code": "512690", "name": "酒ETF", "sector": "酒类"},
    {"code": "159928", "name": "消费ETF", "sector": "消费"},

    # 家电
    {"code": "561120", "name": "家电ETF", "sector": "家用电器"},
    {"code": "159996", "name": "家电ETF基金", "sector": "家用电器"},

    # 电力/公用
    {"code": "561560", "name": "电力ETF", "sector": "电力公用"},
    {"code": "159611", "name": "公用事业ETF", "sector": "公用事业"},

    # 化工
    {"code": "159870", "name": "化工ETF", "sector": "化工"},
    {"code": "516020", "name": "化工龙头ETF", "sector": "化工"},

    # 建材
    {"code": "159745", "name": "建材ETF", "sector": "建材"},

    # 交运
    {"code": "159662", "name": "交运ETF", "sector": "交通运输"},
    {"code": "561320", "name": "运输ETF", "sector": "交通运输"},

    # 传媒/游戏
    {"code": "512980", "name": "传媒ETF", "sector": "传媒游戏"},
    {"code": "159869", "name": "游戏ETF", "sector": "传媒游戏"},

    # 医药
    {"code": "512010", "name": "医药ETF", "sector": "医药"},
    {"code": "512170", "name": "医疗ETF", "sector": "医药"},
    {"code": "159938", "name": "医药卫生ETF", "sector": "医药"},
    {"code": "159647", "name": "中药ETF", "sector": "医药"},

    # 金融
    {"code": "512070", "name": "证券保险ETF", "sector": "保险"},
    {"code": "512880", "name": "证券ETF", "sector": "保险"},
    {"code": "512800", "name": "银行ETF", "sector": "银行"},

    # 科技
    {"code": "159995", "name": "芯片ETF", "sector": "半导体"},
    {"code": "515050", "name": "5GETF", "sector": "电信"},
    {"code": "515880", "name": "通信ETF", "sector": "电信"},
    {"code": "159605", "name": "中概互联ETF", "sector": "互联网"},
    {"code": "513180", "name": "恒生科技ETF", "sector": "互联网"},
    {"code": "560800", "name": "数字经济ETF", "sector": "数字经济"},
    {"code": "159732", "name": "消费电子ETF", "sector": "电子"},

    # 汽车/新能源
    {"code": "516110", "name": "汽车ETF", "sector": "汽车"},
    {"code": "516160", "name": "新能源ETF", "sector": "新能源"},
    {"code": "515790", "name": "光伏ETF", "sector": "光伏"},
    {"code": "159755", "name": "电池ETF", "sector": "新能源"},

    # 稀土
    {"code": "516150", "name": "稀土ETF", "sector": "稀土"},

    # 机器人
    {"code": "562500", "name": "机器人ETF", "sector": "机器人"},

    # 地产/基建
    {"code": "512200", "name": "房地产ETF", "sector": "地产"},
    {"code": "516970", "name": "基建ETF", "sector": "工业"},

    # 军工
    {"code": "512660", "name": "军工ETF", "sector": "工业"},

    # 农业/养殖
    {"code": "159865", "name": "养殖ETF", "sector": "养殖"},
    {"code": "159766", "name": "旅游ETF", "sector": "旅游"},
]

# =============================================================================
# 数据获取（复用新浪A股接口，ETF也是A股代码）
# =============================================================================

def get_etf_data(code):
    """获取ETF日线数据 — 新浪接口"""
    try:
        if code.startswith('5'):
            prefix = 'sh'
        elif code.startswith(('0', '1', '3')):
            prefix = 'sz'
        else:
            prefix = 'sz'

        full_code = f"{prefix}{code}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://finance.sina.com.cn'
        }
        url = f'https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketData.getKLineData?symbol={full_code}&scale=240&ma=no&datalen=300'
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data and len(data) > 0:
                df = pd.DataFrame(data)
                df['日期'] = pd.to_datetime(df['day'])
                for c in ['close', 'high', 'low', 'open']:
                    df[c] = df[c].astype(float)
                df = df.rename(columns={'close': '收盘', 'high': '最高', 'low': '最低', 'open': '开盘'})
                return df
    except Exception:
        pass
    return None


# =============================================================================
# 策略核心函数（与macd_screener.py一致）
# =============================================================================

def calculate_macd(df, fast=12, slow=26, signal=9):
    df = df.copy()
    close_col = '收盘' if '收盘' in df.columns else 'close'
    df['EMA12'] = df[close_col].ewm(span=fast, adjust=False).mean()
    df['EMA26'] = df[close_col].ewm(span=slow, adjust=False).mean()
    df['DIF'] = df['EMA12'] - df['EMA26']
    df['DEA'] = df['DIF'].ewm(span=signal, adjust=False).mean()
    df['MACD'] = (df['DIF'] - df['DEA']) * 2
    return df


def find_underwater_golden_cross(df):
    golden_crosses = []
    for i in range(1, len(df)):
        if df['DIF'].iloc[i-1] < df['DEA'].iloc[i-1] and df['DIF'].iloc[i] > df['DEA'].iloc[i]:
            if df['DIF'].iloc[i] < 0 and df['DEA'].iloc[i] < 0:
                close_val = df['收盘'].iloc[i] if '收盘' in df.columns else df['close'].iloc[i]
                golden_crosses.append({
                    'index': i,
                    'date': df['日期'].iloc[i],
                    'close': close_val,
                    'dif': df['DIF'].iloc[i],
                    'dea': df['DEA'].iloc[i]
                })
    return golden_crosses


def check_above_ma200(df):
    """检查最新收盘价是否 > 200日均线"""
    close_col = '收盘' if '收盘' in df.columns else 'close'
    if len(df) < 200:
        return False, None
    ma200 = df[close_col].tail(200).mean()
    latest_close = df[close_col].iloc[-1]
    return latest_close > ma200, round(ma200, 2)


def check_escape_rule(df, gc_idx):
    high_col = '最高' if '最高' in df.columns else 'high'
    low_col = '最低' if '最低' in df.columns else 'low'
    date_col = '日期' if '日期' in df.columns else 'date'

    escape_results = []
    search_start = max(0, gc_idx - 7)
    search_end = min(len(df) - 3, gc_idx + 10)

    for escape_idx in range(search_start, search_end + 1):
        escape_high = df[high_col].iloc[escape_idx]

        for start_offset in [1, 2]:
            start = escape_idx + start_offset
            if start + 2 >= len(df):
                continue

            all_exceed = True
            for j in range(start, start + 3):
                if df[low_col].iloc[j] <= escape_high:
                    all_exceed = False
                    break

            if all_exceed:
                timing = "金叉前" if escape_idx < gc_idx else "金叉后"
                escape_results.append({
                    'escape_date': df[date_col].iloc[escape_idx],
                    'escape_high': escape_high,
                    'start_offset': f"逃逸日后{start_offset}天",
                    'timing': timing
                })
                break

    return escape_results


# =============================================================================
# 筛选主程序
# =============================================================================

def main():
    print("=" * 70)
    print("  行业ETF选股器 — MACD水下金叉 + 3天逃逸法则")
    print("=" * 70)
    print(f"  运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  条件: 最近7交易日 MACD水下金叉 + 金叉前7~后10天 3天逃逸法则 + >MA200")
    print(f"  ETF数量: {len(INDUSTRY_ETFS)} 只")

    results = []
    success = 0
    fail = 0

    for i, etf in enumerate(INDUSTRY_ETFS):
        code = etf['code']
        name = etf['name']
        sector = etf['sector']
        print(f"  [{i+1:>2}/{len(INDUSTRY_ETFS)}] {code} {name} ({sector})", end="", flush=True)

        try:
            df = get_etf_data(code)
            if df is None or len(df) < 40:
                print(f" -> 数据获取失败")
                fail += 1
                time.sleep(0.3)
                continue

            success += 1
            df = calculate_macd(df)
            above_ma200, ma200_val = check_above_ma200(df)
            if not above_ma200:
                msg = f" -> 低于MA200({ma200_val})" if ma200_val else " -> 数据不足200日"
                print(msg)
                time.sleep(0.2)
                continue

            golden_crosses = find_underwater_golden_cross(df)

            if not golden_crosses:
                print(f" -> 无水下金叉")
                time.sleep(0.2)
                continue

            latest_idx = len(df) - 1
            recent_gcs = []
            for gc in golden_crosses:
                trading_days = latest_idx - gc['index']
                if 0 <= trading_days <= 7:
                    gc['days_ago'] = trading_days
                    recent_gcs.append(gc)

            if not recent_gcs:
                print(f" -> 近期无金叉")
                time.sleep(0.2)
                continue

            found = False
            for gc in recent_gcs:
                escape_results = check_escape_rule(df, gc['index'])
                if escape_results:
                    escape = escape_results[0]
                    results.append({
                        'ETF代码': code,
                        'ETF名称': name,
                        '行业板块': sector,
                        '水下金叉日期': gc['date'].strftime('%Y-%m-%d'),
                        '金叉收盘价': round(gc['close'], 2),
                        'DIF值': round(gc['dif'], 4),
                        'DEA值': round(gc['dea'], 4),
                        '逃逸日': escape['escape_date'].strftime('%Y-%m-%d'),
                        '逃逸日最高价': round(escape['escape_high'], 2),
                        '逃逸时机': escape['timing'],
                        '距今天数': gc['days_ago']
                    })
                    found = True

            if found:
                print(f" -> [MATCH] 符合条件!")
            else:
                print(f" -> 无逃逸法则")

            time.sleep(0.15)

        except Exception:
            print(f" -> 处理异常")
            time.sleep(0.3)
            continue

    # 汇总
    print(f"\n{'='*70}")
    print(f"  筛选结果: 共 {len(results)} 只行业ETF符合条件")
    print(f"  数据统计: 成功 {success}, 失败 {fail}")
    print(f"{'='*70}")

    if results:
        result_df = pd.DataFrame(results)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', 200)
        pd.set_option('display.max_colwidth', 20)
        print(f"\n{result_df.to_string(index=False)}")

        print(f"\n  符合条件板块一览:")
        for _, row in result_df.iterrows():
            print(f"    {row['ETF代码']} {row['ETF名称']} [{row['行业板块']}] 金叉{row['水下金叉日期']}({row['距今天数']}天前) {row['逃逸时机']}")

        output_file = f"ETF选股结果_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        result_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n  结果已保存至: {output_file}")
    else:
        print("\n  当前无行业ETF符合MACD水下金叉+逃逸法则")

    return results


if __name__ == "__main__":
    main()

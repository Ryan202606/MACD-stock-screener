"""
MACD选股策略 — 统一选股器
支持三大股票池: 恒生指数(HSI)、恒生科技指数(HSTECH)、沪深300(CSI300)
策略条件: MACD水下金叉(7交易日内) + 3天逃逸法则(金叉前7~后10天) + >MA200
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import json
import time
import warnings
warnings.filterwarnings('ignore')

# =============================================================================
# 恒生科技指数成分股 (30只)
# =============================================================================

HSTECH_STOCKS = [
    {"code": "00700", "name": "腾讯控股"},
    {"code": "09988", "name": "阿里巴巴-W"},
    {"code": "03690", "name": "美团-W"},
    {"code": "09618", "name": "京东集团-SW"},
    {"code": "09999", "name": "网易-S"},
    {"code": "01024", "name": "快手-W"},
    {"code": "09888", "name": "百度集团-SW"},
    {"code": "09626", "name": "哔哩哔哩-W"},
    {"code": "01211", "name": "比亚迪股份"},
    {"code": "02015", "name": "理想汽车-W"},
    {"code": "09868", "name": "小鹏汽车-W"},
    {"code": "09866", "name": "蔚来-SW"},
    {"code": "09863", "name": "零跑汽车"},
    {"code": "00981", "name": "中芯国际"},
    {"code": "01347", "name": "华虹半导体"},
    {"code": "02382", "name": "舜宇光学科技"},
    {"code": "00285", "name": "比亚迪电子"},
    {"code": "01810", "name": "小米集团-W"},
    {"code": "00992", "name": "联想集团"},
    {"code": "03888", "name": "金山软件"},
    {"code": "00268", "name": "金蝶国际"},
    {"code": "00020", "name": "商汤-W"},
    {"code": "09660", "name": "地平线机器人-W"},
    {"code": "01698", "name": "腾讯音乐-SW"},
    {"code": "06618", "name": "京东健康"},
    {"code": "00241", "name": "阿里健康"},
    {"code": "06690", "name": "海尔智家"},
    {"code": "09961", "name": "携程集团-S"},
    {"code": "00780", "name": "同程旅行"},
    {"code": "02018", "name": "瑞声科技"},
]

# =============================================================================
# 恒生指数成分股 (82只)
# =============================================================================

HSI_STOCKS = [
    {"code": "00700", "name": "腾讯控股"},
    {"code": "09988", "name": "阿里巴巴-W"},
    {"code": "01398", "name": "工商银行"},
    {"code": "00941", "name": "中国移动"},
    {"code": "00005", "name": "汇丰控股"},
    {"code": "00857", "name": "中国石油股份"},
    {"code": "00939", "name": "建设银行"},
    {"code": "03988", "name": "中国银行"},
    {"code": "00883", "name": "中国海洋石油"},
    {"code": "03968", "name": "招商银行"},
    {"code": "03690", "name": "美团-W"},
    {"code": "02318", "name": "中国平安"},
    {"code": "01299", "name": "友邦保险"},
    {"code": "01088", "name": "中国神华"},
    {"code": "01211", "name": "比亚迪股份"},
    {"code": "00386", "name": "中国石油化工股份"},
    {"code": "09999", "name": "网易-S"},
    {"code": "09669", "name": "农夫山泉"},
    {"code": "02899", "name": "紫金矿业"},
    {"code": "01810", "name": "小米集团-W"},
    {"code": "09618", "name": "京东集团-SW"},
    {"code": "00388", "name": "香港交易所"},
    {"code": "02628", "name": "中国人寿"},
    {"code": "09888", "name": "百度集团-SW"},
    {"code": "06690", "name": "海尔智家"},
    {"code": "02020", "name": "安踏体育"},
    {"code": "09961", "name": "携程集团-S"},
    {"code": "02388", "name": "中银香港"},
    {"code": "02015", "name": "理想汽车-W"},
    {"code": "00267", "name": "中信股份"},
    {"code": "00016", "name": "新鸿基地产"},
    {"code": "01109", "name": "华润置地"},
    {"code": "00011", "name": "恒生银行"},
    {"code": "00669", "name": "创科实业"},
    {"code": "00762", "name": "中国联通"},
    {"code": "00688", "name": "中国海外发展"},
    {"code": "00066", "name": "港铁公司"},
    {"code": "00027", "name": "银河娱乐"},
    {"code": "01928", "name": "金沙中国"},
    {"code": "00002", "name": "中电控股"},
    {"code": "00001", "name": "长和"},
    {"code": "01876", "name": "百威亚太"},
    {"code": "00981", "name": "中芯国际"},
    {"code": "02313", "name": "申洲国际"},
    {"code": "00291", "name": "华润啤酒"},
    {"code": "01113", "name": "长实集团"},
    {"code": "00012", "name": "恒基地产"},
    {"code": "00992", "name": "联想集团"},
    {"code": "00003", "name": "香港中华煤气"},
    {"code": "01038", "name": "长江基建集团"},
    {"code": "01929", "name": "周大福"},
    {"code": "03692", "name": "翰森制药"},
    {"code": "06030", "name": "中信证券"},
    {"code": "06862", "name": "海底捞"},
    {"code": "01378", "name": "中国宏桥"},
    {"code": "00175", "name": "吉利汽车"},
    {"code": "06618", "name": "京东健康"},
    {"code": "00006", "name": "电能实业"},
    {"code": "00836", "name": "华润电力"},
    {"code": "00823", "name": "领展房产基金"},
    {"code": "00960", "name": "龙湖集团"},
    {"code": "01103", "name": "石药集团"},
    {"code": "02688", "name": "新奥能源"},
    {"code": "01997", "name": "九龙仓置业"},
    {"code": "00316", "name": "东方海外国际"},
    {"code": "00288", "name": "万洲国际"},
    {"code": "01209", "name": "华润万象生活"},
    {"code": "00231", "name": "平安保险"},
    {"code": "01099", "name": "国药控股"},
    {"code": "00229", "name": "利丰"},
    {"code": "00233", "name": "明源云"},
    {"code": "01177", "name": "中国生物制药"},
    {"code": "00241", "name": "阿里健康"},
    {"code": "00968", "name": "信义光能"},
    {"code": "00322", "name": "康师傅控股"},
    {"code": "02382", "name": "舜宇光学科技"},
    {"code": "01001", "name": "百胜中国"},
    {"code": "00868", "name": "信义玻璃"},
    {"code": "00881", "name": "中升控股"},
    {"code": "01044", "name": "恒安国际"},
    {"code": "00017", "name": "新世界发展"},
    {"code": "06098", "name": "碧桂园服务"},
]

# =============================================================================
# 港股行业 → ETF映射
# =============================================================================

HK_INDUSTRY = {
    '00883': ('石油能源', '159945', '能源ETF'),
    '00857': ('石油能源', '159945', '能源ETF'),
    '00386': ('石油能源', '159945', '能源ETF'),
    '01088': ('煤炭', '515220', '煤炭ETF'),
    '01171': ('煤炭', '515220', '煤炭ETF'),
    '02899': ('有色金属', '512400', '有色金属ETF'),
    '02688': ('电力公用', '561560', '电力ETF'),
    '00836': ('电力公用', '561560', '电力ETF'),
    '02382': ('电子', '159732', '消费电子ETF'),
    '00981': ('半导体', '159995', '芯片ETF'),
    '01347': ('半导体', '159995', '芯片ETF'),
    '00700': ('互联网', '513180', '恒生科技ETF'),
    '09988': ('互联网', '513180', '恒生科技ETF'),
    '03690': ('互联网', '513180', '恒生科技ETF'),
    '09618': ('互联网', '513180', '恒生科技ETF'),
    '09999': ('互联网', '513180', '恒生科技ETF'),
    '01024': ('互联网', '513180', '恒生科技ETF'),
    '09888': ('互联网', '513180', '恒生科技ETF'),
    '09626': ('互联网', '513180', '恒生科技ETF'),
    '01810': ('互联网', '513180', '恒生科技ETF'),
    '02015': ('汽车', '516110', '汽车ETF'),
    '01211': ('汽车', '516110', '汽车ETF'),
    '09868': ('汽车', '516110', '汽车ETF'),
    '00175': ('汽车', '516110', '汽车ETF'),
    '02020': ('消费', '159928', '消费ETF'),
    '06862': ('消费', '159928', '消费ETF'),
    '09669': ('食品饮料', '515170', '食品饮料ETF'),
    '00291': ('酒类', '512690', '酒ETF'),
    '01876': ('酒类', '512690', '酒ETF'),
    '01299': ('保险', '512070', '证券保险ETF'),
    '02318': ('保险', '512070', '证券保险ETF'),
    '02628': ('保险', '512070', '证券保险ETF'),
    '03968': ('银行', '512800', '银行ETF'),
    '01398': ('银行', '512800', '银行ETF'),
    '00939': ('银行', '512800', '银行ETF'),
    '03988': ('银行', '512800', '银行ETF'),
    '00011': ('银行', '512800', '银行ETF'),
    '02388': ('银行', '512800', '银行ETF'),
    '03692': ('医药', '512010', '医药ETF'),
    '06030': ('医药', '512010', '医药ETF'),
    '00669': ('工业', '516970', '基建ETF'),
    '00388': ('金融', '512880', '证券ETF'),
    '00005': ('银行', '512800', '银行ETF'),
}

# =============================================================================
# A股行业关键词 → ETF映射
# =============================================================================

CN_INDUSTRY_KEY = {
    '石油': ('石油能源', '159945', '能源ETF'),
    '能源': ('石油能源', '159945', '能源ETF'),
    '煤炭': ('煤炭', '515220', '煤炭ETF'),
    '有色': ('有色金属', '512400', '有色金属ETF'),
    '黄金': ('有色金属', '512400', '有色金属ETF'),
    '钢铁': ('钢铁', '515210', '钢铁ETF'),
    '化工': ('化工', '159870', '化工ETF'),
    '建材': ('建材', '159745', '建材ETF'),
    '水泥': ('建材', '159745', '建材ETF'),
    '食品': ('食品饮料', '515170', '食品饮料ETF'),
    '饮料': ('食品饮料', '515170', '食品饮料ETF'),
    '酒': ('酒类', '512690', '酒ETF'),
    '家电': ('家用电器', '561120', '家电ETF'),
    '电力': ('电力公用', '561560', '电力ETF'),
    '光伏': ('光伏', '515790', '光伏ETF'),
    '新能源': ('新能源', '516160', '新能源ETF'),
    '电池': ('新能源', '159755', '电池ETF'),
    '汽车': ('汽车', '516110', '汽车ETF'),
    '芯片': ('半导体', '159995', '芯片ETF'),
    '半导体': ('半导体', '159995', '芯片ETF'),
    '电子': ('电子', '159732', '消费电子ETF'),
    '通信': ('电信', '515880', '通信ETF'),
    '互联': ('互联网', '513180', '恒生科技ETF'),
    '软件': ('数字经济', '560800', '数字经济ETF'),
    '传媒': ('传媒游戏', '512980', '传媒ETF'),
    '游戏': ('传媒游戏', '159869', '游戏ETF'),
    '医药': ('医药', '512010', '医药ETF'),
    '医疗': ('医药', '512170', '医疗ETF'),
    '中药': ('医药', '159647', '中药ETF'),
    '证券': ('保险', '512880', '证券ETF'),
    '保险': ('保险', '512070', '证券保险ETF'),
    '银行': ('银行', '512800', '银行ETF'),
    '地产': ('地产', '512200', '房地产ETF'),
    '军工': ('工业', '512660', '军工ETF'),
    '基建': ('工业', '516970', '基建ETF'),
    '交通': ('交通运输', '159662', '交运ETF'),
    '航运': ('交通运输', '561320', '运输ETF'),
    '稀土': ('稀土', '516150', '稀土ETF'),
    '养殖': ('养殖', '159865', '养殖ETF'),
    '旅游': ('旅游', '159766', '旅游ETF'),
    '公用': ('公用事业', '159611', '公用事业ETF'),
}

CN_INDUSTRY_EXACT = {
    '600132': ('食品饮料', '515170', '食品饮料ETF'),
    '600426': ('化工', '159870', '化工ETF'),
    '600515': ('交通运输', '159662', '交运ETF'),
    '600600': ('酒类', '512690', '酒ETF'),
    '600886': ('电力公用', '561560', '电力ETF'),
    '600938': ('石油能源', '159945', '能源ETF'),
    '600989': ('石油能源', '159945', '能源ETF'),
    '601857': ('石油能源', '159945', '能源ETF'),
    '000651': ('家用电器', '561120', '家电ETF'),
    '002555': ('传媒游戏', '512980', '传媒ETF'),
    '002603': ('医药', '512010', '医药ETF'),
}

# =============================================================================
# 数据获取
# =============================================================================

def get_hk_stock_data(code, days=300):
    """港股日线数据 — 腾讯股票接口（前复权）"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://finance.qq.com'
        }
        url = f'https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?_var=kline_dayhfq&param=hk{code},day,,,{days},qfq'
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            return None

        text = resp.text
        if 'kline_dayhfq=' not in text:
            return None

        json_str = text.replace('kline_dayhfq=', '')
        data = json.loads(json_str)

        if 'data' not in data or f'hk{code}' not in data['data']:
            return None

        hk_data = data['data'][f'hk{code}']
        klines = hk_data.get('qfqday') or hk_data.get('day')
        if not klines or len(klines) == 0:
            return None

        cols_count = len(klines[0]) if klines else 0
        if cols_count == 9:
            col_names = ['日期', '开盘', '收盘', '最高', '最低', '成交量', 'extra', '涨跌幅', '成交额']
        elif cols_count >= 11:
            col_names = ['日期', '开盘', '收盘', '最高', '最低', '成交量', 'extra', '涨跌幅', '成交额', 'adjust1', 'adjust2']
        else:
            col_names = ['日期', '开盘', '收盘', '最高', '最低', '成交量']

        df = pd.DataFrame(klines, columns=col_names[:cols_count])
        df = df[['日期', '开盘', '收盘', '最高', '最低', '成交量']]
        for col in ['开盘', '收盘', '最高', '最低', '成交量']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        df = df.dropna()
        df['日期'] = pd.to_datetime(df['日期'])
        df = df.sort_values('日期').reset_index(drop=True)
        if len(df) < 60:
            return None
        return df
    except Exception:
        return None


def fetch_csi300_components():
    """获取沪深300成分股列表 — 多数据源自动切换"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://finance.sina.com.cn'
    }

    # 方法1: 新浪API — 返回JSON数组 [{"symbol":"sh600000"},...]
    try:
        url = 'https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getNameList'
        resp = requests.get(url, params={'page': 1, 'num': 400, 'node': 'hs300'}, headers=headers, timeout=30)
        if resp.status_code == 200 and resp.text.strip():
            items = json.loads(resp.text)
            if isinstance(items, list) and len(items) > 0:
                stocks = []
                for item in items:
                    symbol = item.get('symbol', '')
                    if len(symbol) == 8:  # e.g. sh600000, sz000001
                        market = symbol[:2]
                        code = symbol[2:]
                        stocks.append({
                            'full_code': symbol,
                            'code': code,
                            'market': market
                        })
                if len(stocks) > 200:
                    return stocks
    except Exception:
        pass

    # 方法2: 东财接口
    try:
        url = 'https://push2.eastmoney.com/api/qt/clist/get'
        params = {
            'pn': '1', 'pz': '500', 'po': '1', 'np': '1',
            'fltt': '2', 'invt': '2', 'fid': 'f3',
            'fs': 'b:1+b:2+b:3', 'fields': 'f12,f13,f14',
        }
        resp = requests.get(url, params=params, headers=headers, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            if data and 'data' in data and data['data'] and 'diff' in data['data']:
                items = data['data']['diff']
                stocks = []
                for item in items:
                    code = item.get('f12', '')
                    market = item.get('f13', 0)
                    market_str = 'sh' if market == 1 else 'sz'
                    stocks.append({
                        'full_code': f'{market_str}{code}',
                        'code': code,
                        'market': market_str
                    })
                if len(stocks) > 200:
                    return stocks
    except Exception:
        pass

    return []


def get_cn_stock_data(full_code):
    """A股日线数据 — 新浪接口（前复权）"""
    try:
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


def get_cn_stock_name(market, code):
    """获取A股股票名称 — 查询新浪接口"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0',
            'Referer': 'https://finance.sina.com.cn'
        }
        url = f'https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketData.getKLineData?symbol={market}{code}&scale=240&ma=no&datalen=1'
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data and len(data) > 0:
                return data[0].get('name', code)
    except Exception:
        pass
    return code


# =============================================================================
# 策略核心函数
# =============================================================================

def calculate_macd(df, fast=12, slow=26, signal=9):
    """计算MACD指标"""
    df = df.copy()
    close_col = '收盘' if '收盘' in df.columns else 'close'
    df['EMA12'] = df[close_col].ewm(span=fast, adjust=False).mean()
    df['EMA26'] = df[close_col].ewm(span=slow, adjust=False).mean()
    df['DIF'] = df['EMA12'] - df['EMA26']
    df['DEA'] = df['DIF'].ewm(span=signal, adjust=False).mean()
    df['MACD'] = (df['DIF'] - df['DEA']) * 2
    return df


def find_underwater_golden_cross(df):
    """查找MACD水下金叉"""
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


def check_deep_water(gc, threshold=-0.15):
    """深水金叉：DIF <= threshold（默认-0.15）"""
    return gc['dif'] <= threshold


def check_clean_entanglement(df, gc_idx, window=30, max_prior_crosses=1):
    """MACD干净度：金叉前window天内 DIF/DEA交叉次数 <= max_prior_crosses + 1（含当前金叉）"""
    start = max(0, gc_idx - window)
    cross_count = 0
    for i in range(start + 1, gc_idx + 1):
        prev = df['DIF'].iloc[i-1] < df['DEA'].iloc[i-1]
        curr = df['DIF'].iloc[i] > df['DEA'].iloc[i]
        if prev and curr:
            cross_count += 1
        prev_death = df['DIF'].iloc[i-1] > df['DEA'].iloc[i-1]
        curr_death = df['DIF'].iloc[i] < df['DEA'].iloc[i]
        if prev_death and curr_death:
            cross_count += 1
    return cross_count <= max_prior_crosses + 1


def check_above_ma200(df):
    """检查最新收盘价是否 > 200日均线"""
    close_col = '收盘' if '收盘' in df.columns else 'close'
    if len(df) < 200:
        return False, None
    ma200 = df[close_col].tail(200).mean()
    latest_close = df[close_col].iloc[-1]
    return latest_close > ma200, round(ma200, 2)


def check_escape_rule(df, gc_idx):
    """
    检查3天逃逸法则
    逃逸日最高价 < 后续4天内任意连续3天的最低价
    搜索范围：金叉前7天 ~ 金叉后10天
    """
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
            exceed_days = []
            for j in range(start, start + 3):
                low = df[low_col].iloc[j]
                if low > escape_high:
                    exceed_days.append({
                        'date': df[date_col].iloc[j],
                        'low': low,
                        'high': df[high_col].iloc[j]
                    })
                else:
                    all_exceed = False
                    break

            if all_exceed and len(exceed_days) == 3:
                timing = "金叉前" if escape_idx < gc_idx else "金叉后"
                escape_results.append({
                    'escape_date': df[date_col].iloc[escape_idx],
                    'escape_high': escape_high,
                    'exceed_days': exceed_days,
                    'start_offset': f"逃逸日后{start_offset}天",
                    'timing': timing
                })
                break

    return escape_results


# =============================================================================
# 行业分类
# =============================================================================

def get_stock_industry(code, market='hk'):
    if market == 'hk':
        if code in HK_INDUSTRY:
            return HK_INDUSTRY[code]
        return ('', '', '')
    else:
        return get_stock_industry_by_name(code, '')


def get_stock_industry_by_name(code, name):
    if code in CN_INDUSTRY_EXACT:
        return CN_INDUSTRY_EXACT[code]
    for keyword, mapping in CN_INDUSTRY_KEY.items():
        if keyword in name:
            return mapping
    return ('', '', '')


# =============================================================================
# 筛选引擎
# =============================================================================

def screen_hk_pool(pool_name, stocks):
    """筛选港股池（HSI / HSTECH）"""
    results = []
    success_count = 0
    error_count = 0
    total = len(stocks)

    print(f"\n{'='*60}")
    print(f"  {pool_name} ({total} 只)")
    print(f"{'='*60}")

    for i, stock in enumerate(stocks):
        code = stock['code']
        name = stock['name']
        print(f"  [{i+1:>3}/{total}] {name} ({code})", end="", flush=True)

        try:
            df = get_hk_stock_data(code)
            if df is None or len(df) < 60:
                print(f" -> 数据获取失败")
                error_count += 1
                time.sleep(0.3)
                continue

            success_count += 1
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
                    industry, etf_code, etf_name = get_stock_industry(code, 'hk')
                    deep = check_deep_water(gc)
                    clean = check_clean_entanglement(df, gc['index'])
                    results.append({
                        '股票池': pool_name,
                        '股票代码': code,
                        '股票名称': name,
                        '行业': industry,
                        '行业ETF': etf_code,
                        'ETF名称': etf_name,
                        '水下金叉日期': gc['date'].strftime('%Y-%m-%d'),
                        '金叉收盘价': round(gc['close'], 2),
                        'DIF值': round(gc['dif'], 4),
                        'DEA值': round(gc['dea'], 4),
                        '逃逸日': escape['escape_date'].strftime('%Y-%m-%d'),
                        '逃逸日最高价': round(escape['escape_high'], 2),
                        '逃逸时机': escape['timing'],
                        '距今天数': gc['days_ago'],
                        '二次筛选': '通过' if (deep and clean) else '未通过',
                        '深水': '是' if deep else '否',
                        '金叉干净': '是' if clean else '否'
                    })
                    found = True

            if found:
                print(f" -> [MATCH] 符合条件 | {industry} {etf_code}")
            else:
                print(f" -> 无逃逸法则")

            time.sleep(0.3)

        except Exception:
            print(f" -> 处理异常")
            time.sleep(0.3)
            continue

    print(f"\n  {pool_name} 汇总: 数据成功 {success_count}, 失败 {error_count}, 符合条件 {len(results)}")
    return results


def screen_csi300_pool():
    """筛选沪深300池"""
    results = []

    print(f"\n{'='*60}")
    print(f"  沪深300 (CSI300)")
    print(f"{'='*60}")

    print("  正在获取成分股列表...")
    stocks = fetch_csi300_components()
    if not stocks:
        print("  × 无法获取沪深300成分股列表")
        return results

    print(f"  成功获取 {len(stocks)} 只成分股")
    total = len(stocks)
    success_count = 0

    for i, stock in enumerate(stocks):
        full_code = stock['full_code']
        code = stock['code']
        market = stock['market']

        df = get_cn_stock_data(full_code)
        if df is None or len(df) < 40:
            continue

        df = calculate_macd(df)
        above_ma200, _ = check_above_ma200(df)
        if not above_ma200:
            continue

        golden_crosses = find_underwater_golden_cross(df)

        if not golden_crosses:
            continue

        latest_idx = len(df) - 1
        recent_gcs = []
        for gc in golden_crosses:
            trading_days = latest_idx - gc['index']
            if 0 <= trading_days <= 7:
                gc['days_ago'] = trading_days
                recent_gcs.append(gc)

        if not recent_gcs:
            continue

        found = False
        for gc in recent_gcs:
            escape_results = check_escape_rule(df, gc['index'])
            if escape_results:
                name = get_cn_stock_name(market, code)
                escape = escape_results[0]
                industry, etf_code, etf_name = get_stock_industry_by_name(code, name)
                deep = check_deep_water(gc)
                clean = check_clean_entanglement(df, gc['index'])
                results.append({
                    '股票池': '沪深300',
                    '股票代码': code,
                    '股票名称': name,
                    '市场': '深圳' if market == 'sz' else '上海',
                    '行业': industry,
                    '行业ETF': etf_code,
                    'ETF名称': etf_name,
                    '水下金叉日期': gc['date'].strftime('%Y-%m-%d'),
                    '金叉收盘价': round(gc['close'], 2),
                    'DIF值': round(gc['dif'], 4),
                    'DEA值': round(gc['dea'], 4),
                    '逃逸日': escape['escape_date'].strftime('%Y-%m-%d'),
                    '逃逸日最高价': round(escape['escape_high'], 2),
                    '逃逸时机': escape['timing'],
                    '距今天数': gc['days_ago'],
                    '二次筛选': '通过' if (deep and clean) else '未通过',
                    '深水': '是' if deep else '否',
                    '金叉干净': '是' if clean else '否'
                })
                success_count += 1
                found = True
                print(f"  [{i+1:>4}/{total}] {code} {name} -> [MATCH] 符合条件 | {industry} {etf_code}")

        if not found:
            pass

        time.sleep(0.1)

    print(f"\n  沪深300 汇总: 共检查 {total} 只, 符合条件 {len(results)}")
    return results

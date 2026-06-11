"""
MACD选股策略 — 每日自动运行 + 邮件通知
每天运行一次，筛选个股和行业ETF，汇总发送邮件
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import traceback

# =============================================================================
# 邮件配置
# =============================================================================

EMAIL_CONFIG = {
    'smtp_server': 'smtp.qq.com',
    'smtp_port': 465,
    'sender_email': '1134230834@qq.com',
    'sender_password': 'xxfqhvvxvtnngbij',
    'receiver_emails': ['1134230834@qq.com', '2273297758@qq.com'],
}

# =============================================================================
# 邮件发送
# =============================================================================

def send_email(subject, html_content):
    try:
        sender = EMAIL_CONFIG['sender_email']
        receivers = EMAIL_CONFIG['receiver_emails']

        server = smtplib.SMTP_SSL(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port'])
        server.login(sender, EMAIL_CONFIG['sender_password'])

        for addr in receivers:
            msg = MIMEMultipart('alternative')
            msg['From'] = sender
            msg['To'] = addr
            msg['Subject'] = subject
            msg.attach(MIMEText(html_content, 'html', 'utf-8'))
            server.send_message(msg)
            print(f"  邮件发送成功! -> {addr}")

        server.quit()
        return True
    except Exception as e:
        print(f"  邮件发送失败: {e}")
        return False


# =============================================================================
# HTML生成
# =============================================================================

STYLE = """
<style>
  body { font-family: 'Microsoft YaHei', Arial, sans-serif; background: #f5f5f5; padding: 20px; }
  .container { max-width: 720px; margin: 0 auto; background: #fff; border-radius: 8px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
  h1 { color: #1a1a2e; border-bottom: 3px solid #e94560; padding-bottom: 10px; }
  h2 { color: #16213e; margin-top: 24px; }
  .summary { background: #e8f4fd; border-radius: 6px; padding: 16px; margin: 16px 0; }
  .summary b { color: #e94560; }
  table { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 13px; }
  th { background: #16213e; color: #fff; padding: 8px 10px; text-align: center; }
  td { border: 1px solid #ddd; padding: 6px 10px; text-align: center; }
  tr:nth-child(even) { background: #f9f9f9; }
  .match { color: #e94560; font-weight: bold; }
  .etf-group { display: inline-block; background: #16213e; color: #fff; padding: 2px 8px; border-radius: 3px; margin: 2px; font-size: 12px; }
  .footer { color: #999; font-size: 12px; margin-top: 24px; border-top: 1px solid #eee; padding-top: 12px; }
</style>
"""


def build_html(stock_df, etf_df, run_time, stock_pools, etf_total):
    """构建HTML邮件内容"""

    stock_count = len(stock_df)
    etf_count = len(etf_df)

    # 去重个股数
    unique_stocks = stock_df.drop_duplicates(subset=['股票代码']).shape[0] if stock_count > 0 else 0

    html = f"""<html><head><meta charset="utf-8">{STYLE}</head><body><div class="container">
<h1>每日选股报告</h1>
<p>运行时间: {run_time}</p>

<div class="summary">
  <b>符合条件:</b> 个股 <b>{unique_stocks}</b> 只 / ETF <b>{etf_count}</b> 只
</div>
"""

    # 个股部分
    if stock_count > 0:
        html += f"<h2>符合条件的个股 ({unique_stocks}只)</h2>"
        html += """<table><tr>
            <th>股票池</th><th>代码</th><th>名称</th><th>行业</th><th>行业ETF</th>
            <th>金叉日期</th><th>收盘价</th><th>DIF</th><th>DEA</th>
            <th>逃逸日</th><th>时机</th><th>距今</th></tr>"""

        for _, row in stock_df.iterrows():
            html += f"""<tr>
                <td>{row.get('股票池','')}</td>
                <td>{row.get('股票代码','')}</td>
                <td>{row.get('股票名称','')}</td>
                <td>{row.get('行业','')}</td>
                <td><span class="etf-group">{row.get('行业ETF','')} {row.get('ETF名称','')}</span></td>
                <td>{row.get('水下金叉日期','')}</td>
                <td>{row.get('金叉收盘价','')}</td>
                <td>{row.get('DIF值','')}</td>
                <td>{row.get('DEA值','')}</td>
                <td>{row.get('逃逸日','')}</td>
                <td>{row.get('逃逸时机','')}</td>
                <td>{row.get('距今天数','')}天</td></tr>"""

        html += "</table>"

        # ETF分布
        if '行业ETF' in stock_df.columns:
            etf_groups = stock_df.groupby(['行业ETF','ETF名称']).agg(
                数量=('股票代码','count'),
                股票=('股票名称',lambda x: '、'.join(x))
            ).reset_index()
            html += "<h3>行业ETF分布</h3><table><tr><th>ETF</th><th>板块</th><th>数量</th><th>股票</th></tr>"
            for _, g in etf_groups.iterrows():
                html += f"<tr><td>{g['行业ETF']}</td><td>{g['ETF名称']}</td><td>{int(g['数量'])}</td><td>{g['股票']}</td></tr>"
            html += "</table>"
    else:
        html += "<h2>符合条件的个股</h2><p>今日无符合条件的个股。</p>"

    # 二次筛选：深水+金叉干净
    if stock_count > 0 and '二次筛选' in stock_df.columns:
        deep_df = stock_df[stock_df['二次筛选'] == '通过'].copy()
        deep_count = len(deep_df)
        if deep_count > 0:
            html += f"<h2>二次筛选 — 深水金叉+无纠缠 ({deep_count}只)</h2>"
            html += """<table><tr>
                <th>股票池</th><th>代码</th><th>名称</th><th>行业</th><th>行业ETF</th>
                <th>金叉日期</th><th>DIF</th><th>DEA</th><th>逃逸日</th><th>时机</th><th>距今</th></tr>"""
            for _, row in deep_df.iterrows():
                html += f"""<tr>
                    <td>{row.get('股票池','')}</td>
                    <td>{row.get('股票代码','')}</td>
                    <td>{row.get('股票名称','')}</td>
                    <td>{row.get('行业','')}</td>
                    <td><span class="etf-group">{row.get('行业ETF','')} {row.get('ETF名称','')}</span></td>
                    <td>{row.get('水下金叉日期','')}</td>
                    <td>{row.get('DIF值','')}</td>
                    <td>{row.get('DEA值','')}</td>
                    <td>{row.get('逃逸日','')}</td>
                    <td>{row.get('逃逸时机','')}</td>
                    <td>{row.get('距今天数','')}天</td></tr>"""
            html += "</table>"
        else:
            html += "<h2>二次筛选 — 深水金叉+无纠缠</h2><p>今日无股票通过二次筛选。</p>"

    # ETF部分
    if etf_count > 0:
        html += f"<h2>符合条件的行业ETF ({etf_count}只)</h2>"
        html += """<table><tr>
            <th>代码</th><th>名称</th><th>行业板块</th>
            <th>金叉日期</th><th>收盘价</th><th>DIF</th><th>DEA</th>
            <th>逃逸日</th><th>时机</th><th>距今</th></tr>"""
        for _, row in etf_df.iterrows():
            html += f"""<tr>
                <td>{row.get('ETF代码','')}</td>
                <td>{row.get('ETF名称','')}</td>
                <td>{row.get('行业板块','')}</td>
                <td>{row.get('水下金叉日期','')}</td>
                <td>{row.get('金叉收盘价','')}</td>
                <td>{row.get('DIF值','')}</td>
                <td>{row.get('DEA值','')}</td>
                <td>{row.get('逃逸日','')}</td>
                <td>{row.get('逃逸时机','')}</td>
                <td>{row.get('距今天数','')}天</td></tr>"""
        html += "</table>"
    else:
        html += "<h2>符合条件的行业ETF</h2><p>今日无符合条件的ETF。</p>"

    html += f"""<div class="footer">
本邮件由选股系统自动生成 | {run_time}
</div></div></body></html>"""

    return html


# =============================================================================
# 主程序
# =============================================================================

def main():
    run_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print("=" * 70)
    print(f"  MACD选股策略 — 每日自动运行")
    print(f"  启动时间: {run_time}")
    print("=" * 70)

    stock_results = []
    etf_results = []

    stock_pools_info = {}
    etf_total = 0

    # ---- 1. 个股筛选 ----
    print("\n[1/2] 个股筛选...")
    try:
        from macd_screener import (
            screen_hk_pool, screen_csi300_pool,
            HSTECH_STOCKS, HSI_STOCKS
        )
        stock_pools_info = {
            '恒生指数': len(HSI_STOCKS),
            '恒生科技指数': len(HSTECH_STOCKS),
            '沪深300': 300
        }
        stock_results.extend(screen_hk_pool("恒生指数", HSI_STOCKS))
        stock_results.extend(screen_hk_pool("恒生科技指数", HSTECH_STOCKS))
        stock_results.extend(screen_csi300_pool())
        print(f"  个股完成: {len(stock_results)} 条记录")
    except Exception as e:
        print(f"  个股筛选异常: {e}")
        traceback.print_exc()

    # ---- 2. ETF筛选 ----
    print("\n[2/2] 行业ETF筛选...")
    try:
        from etf_screener import INDUSTRY_ETFS, get_etf_data, calculate_macd, find_underwater_golden_cross, check_escape_rule, check_above_ma200
        etf_total = len(INDUSTRY_ETFS)

        for etf in INDUSTRY_ETFS:
            code = etf['code']
            name = etf['name']
            sector = etf['sector']
            try:
                df = get_etf_data(code)
                if df is None or len(df) < 40:
                    continue
                df = calculate_macd(df)
                above_ma200, _ = check_above_ma200(df)
                if not above_ma200:
                    continue
                gcs = find_underwater_golden_cross(df)
                if not gcs:
                    continue
                latest_idx = len(df) - 1
                recent = []
                for gc in gcs:
                    trading_days = latest_idx - gc['index']
                    if 0 <= trading_days <= 7:
                        gc['days_ago'] = trading_days
                        recent.append(gc)
                if not recent:
                    continue
                for gc in recent:
                    escapes = check_escape_rule(df, gc['index'])
                    if escapes:
                        e = escapes[0]
                        etf_results.append({
                            'ETF代码': code, 'ETF名称': name, '行业板块': sector,
                            '水下金叉日期': gc['date'].strftime('%Y-%m-%d'),
                            '金叉收盘价': round(gc['close'], 2),
                            'DIF值': round(gc['dif'], 4),
                            'DEA值': round(gc['dea'], 4),
                            '逃逸日': e['escape_date'].strftime('%Y-%m-%d'),
                            '逃逸日最高价': round(e['escape_high'], 2),
                            '逃逸时机': e['timing'],
                            '距今天数': gc['days_ago']
                        })
                        break
                time.sleep(0.1)
            except Exception:
                continue
        print(f"  ETF完成: {len(etf_results)} 条记录")
    except Exception as e:
        print(f"  ETF筛选异常: {e}")
        traceback.print_exc()

    # ---- 3. 构建邮件 ----
    print("\n[3/3] 构建并发送邮件...")
    import pandas as pd
    stock_df = pd.DataFrame(stock_results) if stock_results else pd.DataFrame()
    etf_df = pd.DataFrame(etf_results) if etf_results else pd.DataFrame()

    html = build_html(stock_df, etf_df, run_time, stock_pools_info, etf_total)

    # 二次筛选统计
    if len(stock_df) > 0 and '二次筛选' in stock_df.columns:
        deep_count = (stock_df['二次筛选'] == '通过').sum()
        print(f"\n  二次筛选(深水≤-0.15 + 前30天纠缠≤1): {deep_count} 只通过")
        if deep_count > 0:
            deep_stocks = stock_df[stock_df['二次筛选'] == '通过']
            for _, r in deep_stocks.iterrows():
                print(f"    {r.get('股票代码','')} {r.get('股票名称','')} | DIF={r.get('DIF值','')} | 深水={r.get('深水','')} 干净={r.get('金叉干净','')}")

    total_stocks = stock_df.drop_duplicates(subset=['股票代码']).shape[0] if len(stock_df) > 0 else 0
    deep_count = (stock_df['二次筛选'] == '通过').sum() if len(stock_df) > 0 and '二次筛选' in stock_df.columns else 0
    subject = f"{datetime.now().strftime('%Y%m%d')} 最新投资机会（个股+ETF）"

    send_email(subject, html)

    print(f"\n  运行完毕: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  个股 {total_stocks} 只(深水 {deep_count}) | ETF {len(etf_results)} 只")


if __name__ == "__main__":
    main()

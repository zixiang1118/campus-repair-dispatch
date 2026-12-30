"""复算表 2-11（b）的统计结果，并展示错误的加权口径。使用 Python 3.9 或以上版本。"""
import json
from pathlib import Path
from collections import Counter
from statistics import mean

def run():
    records = json.loads(Path(__file__).with_name('五单统计样本.json').read_text(encoding='utf-8-sig'))
    if len(records) != len({t['id'] for t in records}):
        raise ValueError('样本含重复工单号')
    counts = Counter(t['state'] for t in records)
    ratings = [t['rating'] for t in records if t['rating'] is not None]
    incorrectly_weighted = [t['rating'] for t in records if t['rating'] is not None for _ in range(t['rounds'])]
    result = {
        '工单总量':len(records),
        '状态分项':dict(counts),
        '返修工单数':sum(t['reworks']>0 for t in records),
        '已评价工单数':len(ratings),
        '按工单计算的平均分':round(mean(ratings),2) if ratings else None,
        '按派工轮次错误加权的平均分':round(mean(incorrectly_weighted),2) if incorrectly_weighted else None
    }
    expected = {'工单总量':5,'状态分项':{'已关闭':2,'已撤销':1,'待受理':2},'返修工单数':1,
                '已评价工单数':2,'按工单计算的平均分':4.5,'按派工轮次错误加权的平均分':4.33}
    if result != expected:
        raise ValueError('示例与表 2-11（b）的统计口径不符')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    run()


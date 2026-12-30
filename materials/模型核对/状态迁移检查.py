"""按报告表 4-7 检查状态图和原型走查样例。使用 Python 3.9 或以上版本，无第三方依赖。"""
from pathlib import Path
from itertools import product
import json

STATES = ('待受理','待补充','待派工','待接单','维修中','待验收','待评价','已关闭','已撤销')
ROLES = ('师生报修人','后勤管理员','维修人员','系统管理员')
EVENTS = ('受理工单','退回补充','撤销申请','补充重提','派工','接单','申请改派','提交完工','确认验收','申请返修','提交评价')
# 从待受理开始。创建、资料读取、登记用料等不计入下列状态转换。
RULES = [
 ('待受理','后勤管理员','受理工单','待派工','核对资料，记录受理人和时间。'),
 ('待受理','后勤管理员','退回补充','待补充','写明缺项，通知报修人。'),
 ('待受理','师生报修人','撤销申请','已撤销','本人填明原因，终止受理。'),
 ('待补充','师生报修人','补充重提','待受理','原单复核，保留首次提交时间。'),
 ('待补充','师生报修人','撤销申请','已撤销','本人确认，留存撤销理由。'),
 ('待派工','后勤管理员','派工','待接单','无有效指派，新增一轮派工。'),
 ('待接单','维修人员','接单','维修中','核对接收人，登记接单时间。'),
 ('待接单','维修人员','申请改派','待派工','接单前说明原因，结束本轮。'),
 ('维修中','维修人员','申请改派','待派工','说明未完成原因，结束本轮。'),
 ('维修中','维修人员','提交完工','待验收','核对本轮结果和用料，结束指派。'),
 ('待验收','师生报修人','确认验收','待评价','核验最近一次完工，登记时间。'),
 ('待验收','师生报修人','申请返修','待派工','关联完工记录，保留返修原因。'),
 ('待评价','师生报修人','提交评价','已关闭','校验星级，记录唯一评价并关闭。'),
]
def reach(edges, starts):
    visited = set(starts)
    frontier = list(starts)
    while frontier:
        s = frontier.pop()
        for src, dst in edges:
            if src == s and dst not in visited:
                visited.add(dst)
                frontier.append(dst)
    return visited

def require(condition, message):
    if not condition:
        raise ValueError(message)

def check(filename=None):
    transitions = {(s,u,a):d for s,u,a,d,_ in RULES}
    require(len(transitions) == len(RULES), '一个角色和操作在同一源状态出现重复定义')
    combos = set(product(STATES, ROLES, EVENTS))
    require(set(transitions.keys()) <= combos, '源状态、操作者或动作未定义')
    require(set(transitions.values()) <= set(STATES), '目标状态未定义')
    edges = [(s,d) for (s,u,a),d in transitions.items()]
    sinks = set(STATES) - {s for s,d in edges}
    require(sinks == {'已关闭','已撤销'}, '终态集合有误')
    found = reach(edges, ['待受理'])
    require(found == set(STATES), '有不可达状态')
    rev = reach([(d,s) for s,d in edges], sinks)
    require(rev == found, '存在不能通向任何终态的状态')
    require(('待派工','后勤管理员','派工') in transitions, '缺少派工路径')
    require(not any(u == '系统管理员' for s,u,a in transitions), '系统管理岗不能办理工单')
    result = dict(组合总数=len(combos),准许转换=len(transitions),未定义转换=len(combos-set(transitions)),
                  可达状态=len(found),存在终结路径的非终态=len(rev - sinks),无出边状态=sorted(sinks))
    if filename:
        event_data = json.loads(Path(filename).read_text(encoding='utf-8-sig'))
        item = event_data['tickets'][0]
        actors = {'林同学':'师生报修人','后勤值班员':'后勤管理员','维修甲':'维修人员','维修乙':'维修人员'}
        log = item['log']
        require(log[0]['act']=='提交报修' and log[0]['state']=='待受理' and log[0]['user']=='林同学', '创建步骤有误')
        for before, after in zip(log,log[1:]):
            event = after['act']
            if event in ('人工派工','改派工单'):
                event = '派工'
            key = (before['state'], actors[after['user']], event)
            require(transitions.get(key) == after['state'], f'走查记录与状态表不符 {key}')
        require(len(log)==11 and item['state']==log[-1]['state']=='已关闭', '返修样本应含 11 步，最终关闭')
        require(len(item['rounds'])==len(item['done'])==2 and item['reworks']==1, '轮次或返修次数不符')
        require(sum(x['cost'] for x in item['done'])==21 and item['rating']['stars']==4, '费用或评分不符')
        result.update(样例单号=item['id'],原型事件=len(log),样例状态变更=len(log)-1,样例总费用=21,样例评价=4)
    return result

if __name__=='__main__':
    print(json.dumps(check(Path(__file__).with_name('flow.json')),ensure_ascii=False,indent=2))


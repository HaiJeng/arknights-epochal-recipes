"""
生息演算 配方材料反查工具

用法：
    python lookup.py <材料名>       反查：该材料能用于产出哪些物品
    python lookup.py <物品名> --out 正查：该物品由哪些设施和材料产出
    python lookup.py --all          列出所有材料 → 产出关系
    python lookup.py --summary      查看数据库概况
"""

import json
import sys
from collections import defaultdict


def load_recipes(filepath="recipes.json"):
    """加载配方数据库"""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def build_indexes(data):
    """
    构建两个索引：
    1. input_index: 材料名 → 该材料能用于哪些配方的产出
    2. output_index: 产出物名 → 该物品由哪些配方产出
    """
    input_index = defaultdict(list)
    output_index = defaultdict(list)
    recipes = data.get("recipes", [])

    for r in recipes:
        facility = r["facility"]
        level = r["level"]
        inputs = r["inputs"]
        output = r["output"]

        # 产出索引
        output_index[output].append({
            "facility": facility,
            "level": level,
            "inputs": inputs
        })

        # 材料输入索引（排除最终产物自己，只追踪原材料/中间产物）
        for mat in inputs:
            input_index[mat].append({
                "facility": facility,
                "level": level,
                "co_inputs": [m for m in inputs if m != mat],
                "output": output
            })

    return dict(input_index), dict(output_index)


def print_material_lookup(name, input_index, data):
    """查材料能用于产出什么"""
    results = []
    for mat, items in input_index.items():
        if name in mat:
            results.append((mat, items))

    if not results:
        # 检查是否为基础资源
        basic = data.get("basic_resources", [])
        if name in basic:
            print(f"「{name}」是基础资源，暂无加工配方。")
        else:
            print(f"未找到「{name}」相关的配方。")
        return

    for mat, items in results:
        print(f"\n{'='*50}")
        print(f"  材料：{mat}")
        print(f"{'='*50}")
        for item in items:
            co = " + ".join(item["co_inputs"]) if item["co_inputs"] else "（无）"
            print(f"  [{item['facility']} Lv{item['level']}]")
            print(f"    {co} → {item['output']}")


def print_output_lookup(name, output_index):
    """查某物品如何产出"""
    results = []
    for out, items in output_index.items():
        if name in out:
            results.append((out, items))

    if not results:
        print(f"未找到「{name}」的生产配方。")
        return

    for out, items in results:
        print(f"\n{'='*50}")
        print(f"  产物：{out}")
        print(f"{'='*50}")
        for item in items:
            inputs = " + ".join(item["inputs"])
            print(f"  [{item['facility']} Lv{item['level']}] {inputs}")


def print_all(input_index):
    """输出所有材料反查"""
    if not input_index:
        print("数据库中暂无配方。")
        return

    for mat in sorted(input_index.keys()):
        items = input_index[mat]
        outputs = sorted(set(it["output"] for it in items))
        print(f"\n{mat}")
        for out in outputs:
            related = [it for it in items if it["output"] == out]
            for it in related:
                co = " + ".join(it["co_inputs"]) if it["co_inputs"] else "（无）"
                print(f"  ├─ [{it['facility']} Lv{it['level']}] {co} → {out}")


def print_summary(data):
    """输出配方数据库概况"""
    recipes = data.get("recipes", [])
    basic_resources = data.get("basic_resources", [])
    facilities = set(r["facility"] for r in recipes)
    outputs = set(r["output"] for r in recipes)
    inputs = set()
    for r in recipes:
        for mat in r["inputs"]:
            inputs.add(mat)

    print(f"游戏：{data.get('game', '???')}")
    print(f"模式：{data.get('mode', '???')}")
    print(f"更新：{data.get('last_updated', '???')}")
    print(f"\n基础资源：{len(basic_resources)} 种")
    print(f"配方总数：{len(recipes)} 条")
    print(f"加工设施：{len(facilities)} 个")
    print(f"加工材料：{len(inputs)} 种")
    print(f"产物种类：{len(outputs)} 种")
    print(f"\nLv = 生产效率，同一产物 Lv 越高生产越快")
    print(f"\n加工设施列表：")
    for f in sorted(facilities):
        count = sum(1 for r in recipes if r["facility"] == f)
        levels = sorted(set(r["level"] for r in recipes if r["facility"] == f))
        lv_str = ", ".join(f"Lv{l}" for l in levels)
        print(f"  {f}  [{lv_str}] — {count} 配方")


def main():
    data = load_recipes()
    input_index, output_index = build_indexes(data)

    if len(sys.argv) < 2:
        print("用法：")
        print("  python lookup.py <材料名>            查该材料能产出什么")
        print("  python lookup.py <物品名> --out      查该物品如何生产")
        print("  python lookup.py --all               列出所有材料反查")
        print("  python lookup.py --summary           查看数据库概况")
        return

    arg = sys.argv[1]
    is_out_mode = "--out" in sys.argv

    if arg == "--all":
        print_all(input_index)
    elif arg == "--summary":
        print_summary(data)
    elif is_out_mode:
        print_output_lookup(arg, output_index)
    else:
        print_material_lookup(arg, input_index, data)


if __name__ == "__main__":
    main()

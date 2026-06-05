#!/usr/bin/env python3
"""
测试所有 10 种病历类型的保存功能
验证：后端配置、XML 生成、节点顺序、内容映射
"""
import requests
import json
import xml.etree.ElementTree as ET
from typing import Dict, List

BASE_URL = "http://localhost:8000"

# 预期的病历类型配置（根据 PRD v0.9）
# 第一个 sections 列表是前端显示名称（用于生成测试数据）
# 第二个 de_names 列表是 DE 标准名称（用于验证 XML 输出）
EXPECTED_TEMPLATES = {
    "outpatient": {
        "name": "门(急)诊病历",
        "code": "C0002",
        "section_count": 8,
        "sections": ["过敏史", "主诉", "现病史", "既往史", "体格检查", "辅助检查", "诊断", "处理意见"],
        "de_names": ["过敏史", "主诉", "现病史", "既往史", "体格检查", "辅助检查结果", "诊断名称", "治则治法"]
    },
    "admission": {
        "name": "入院记录",
        "code": "C0034",
        "section_count": 13,
        "sections": ["主诉", "现病史", "既往史", "预防接种史", "输血史", "个人史", "月经史",
                     "家族史", "生命体征", "体格检查", "辅助检查", "初步诊断", "诊疗计划"],
        "de_names": ["主诉", "现病史", "既往史", "预防接种史", "输血史", "个人史", "月经史",
                     "家族史", "生命体征", "体格检查", "辅助检查结果", "初步诊断", "诊疗计划"]
    },
    "first_course": {
        "name": "首次病程记录",
        "code": "C0037",
        "section_count": 3,
        "sections": ["主诉", "诊断", "诊疗计划"],
        "de_names": ["主诉", "诊断名称", "诊疗计划"]
    },
    "daily_course": {
        "name": "日常病程记录",
        "code": "C0038",
        "section_count": 4,
        "sections": ["病情变化", "诊断", "诊疗计划", "用药情况"],
        "de_names": ["病情变化", "诊断名称", "诊疗计划", "用药情况"]
    },
    "superior_round": {
        "name": "上级医师查房记录",
        "code": "C0039",
        "section_count": 4,
        "sections": ["查房记录", "诊断", "用药情况", "诊疗计划"],
        "de_names": ["查房记录", "诊断名称", "用药情况", "诊疗计划"]
    },
    "handover": {
        "name": "交接班记录",
        "code": "C0041",
        "section_count": 5,
        "sections": ["主诉", "入院诊断", "目前诊断", "诊疗计划", "住院经过"],
        "de_names": ["主诉", "入院诊断", "目前诊断", "诊疗计划", "住院经过"]
    },
    "discharge_summary": {
        "name": "出院小结",
        "code": "C0053",
        "section_count": 8,
        "sections": ["主要诊断", "入院诊断", "出院诊断", "手术史", "诊疗计划",
                     "住院经过", "出院医嘱", "辅助检查"],
        "de_names": ["主要诊断", "入院诊断", "出院诊断", "手术史", "诊疗计划",
                     "住院经过", "出院医嘱", "辅助检查结果"]
    },
    "discharge_record": {
        "name": "出院记录",
        "code": "C0049",
        "section_count": 5,
        "sections": ["诊断列表", "出院主要诊断", "住院经过", "出院医嘱", "出院情况"],
        "de_names": ["诊断列表", "出院主要诊断", "住院经过", "出院医嘱", "出院情况"]
    },
    "inpatient_summary": {
        "name": "住院病案首页",
        "code": "C0032",
        "section_count": 13,
        "sections": ["生命体征", "诊断", "问题列表", "转诊原因", "出院诊断", "过敏史",
                     "辅助检查", "手术史", "住院史", "住院经过", "行政信息", "诊疗计划", "费用信息"],
        "de_names": ["生命体征", "诊断名称", "问题列表", "转诊原因", "出院诊断", "过敏史",
                     "辅助检查结果", "手术史", "住院史", "住院经过", "行政管理", "诊疗计划", "费用信息"]
    },
    "medical_order": {
        "name": "住院医嘱",
        "code": "C0052",
        "section_count": 2,
        "sections": ["生命体征", "医嘱内容"],
        "de_names": ["生命体征", "医嘱内容"]
    }
}


def generate_test_document(sections: List[str]) -> dict:
    """生成测试用的 Tiptap JSON 文档"""
    content = []
    for idx, section in enumerate(sections):
        content.append({
            "type": "prefixedParagraph",
            "attrs": {"prefix": f"{section}："},
            "content": [
                {"type": "text", "text": f"测试内容 {idx + 1}"}
            ]
        })
    return {"type": "doc", "content": content}


def verify_template_config(template_id: str) -> dict:
    """验证后端模板配置"""
    result = {
        "template_id": template_id,
        "config_ok": False,
        "section_count_ok": False,
        "section_order_ok": False,
        "errors": []
    }

    expected = EXPECTED_TEMPLATES.get(template_id)
    if not expected:
        result["errors"].append(f"未找到预期配置")
        return result

    # 调用后端 API
    try:
        resp = requests.get(f"{BASE_URL}/api/templates/{template_id}", timeout=5)
        if resp.status_code != 200:
            result["errors"].append(f"API 返回 {resp.status_code}")
            return result

        data = resp.json()

        # 验证基本信息
        if data.get("name") != expected["name"]:
            result["errors"].append(f"名称不匹配: {data.get('name')} != {expected['name']}")
        if data.get("code") != expected["code"]:
            result["errors"].append(f"代码不匹配: {data.get('code')} != {expected['code']}")

        # 验证节点数量
        sections = data.get("sections", [])
        if len(sections) != expected["section_count"]:
            result["errors"].append(f"节点数量不匹配: {len(sections)} != {expected['section_count']}")
        else:
            result["section_count_ok"] = True

        # 验证节点顺序（按 order 字段排序）
        sorted_sections = sorted(sections, key=lambda s: s.get("order", 999))
        actual_names = [s.get("displayName") for s in sorted_sections]

        if actual_names != expected["sections"]:
            result["errors"].append(f"节点顺序不匹配")
            result["errors"].append(f"预期: {expected['sections']}")
            result["errors"].append(f"实际: {actual_names}")
        else:
            result["section_order_ok"] = True

        result["config_ok"] = len(result["errors"]) == 0

    except requests.RequestException as e:
        result["errors"].append(f"请求失败: {e}")
    except Exception as e:
        result["errors"].append(f"异常: {e}")

    return result


def verify_xml_generation(template_id: str) -> dict:
    """验证 XML 生成功能"""
    result = {
        "template_id": template_id,
        "xml_ok": False,
        "title_ok": False,
        "code_ok": False,
        "section_order_ok": False,
        "content_mapping_ok": False,
        "errors": []
    }

    expected = EXPECTED_TEMPLATES.get(template_id)
    if not expected:
        result["errors"].append("未找到预期配置")
        return result

    # 生成测试文档
    test_doc = generate_test_document(expected["sections"])

    # 调用保存接口
    try:
        resp = requests.post(
            f"{BASE_URL}/api/xml/save",
            json={
                "content": test_doc,
                "doc_id": "TEST123",
                "template_id": template_id
            },
            timeout=10
        )

        if resp.status_code != 200:
            result["errors"].append(f"API 返回 {resp.status_code}")
            return result

        data = resp.json()
        xml_path = data.get("cda_path")

        if not xml_path:
            result["errors"].append("未返回 XML 文件路径")
            return result

        # 解析生成的 XML 文件
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # 定义命名空间
            ns = {'cda': 'urn:hl7-org:v3'}

            # 验证 title 标签
            title_elem = root.find('.//cda:title', ns)
            if title_elem is not None:
                if title_elem.text == expected["name"]:
                    result["title_ok"] = True
                else:
                    result["errors"].append(f"title 不匹配: {title_elem.text} != {expected['name']}")
            else:
                result["errors"].append("未找到 title 标签")

            # 验证 code 标签
            code_elem = root.find('.//cda:code[@codeSystem="2.16.156.10011.2.4"]', ns)
            if code_elem is not None:
                if code_elem.get("code") == expected["code"]:
                    result["code_ok"] = True
                else:
                    result["errors"].append(f"code 不匹配: {code_elem.get('code')} != {expected['code']}")
            else:
                result["errors"].append("未找到 code 标签")

            # 验证 section 节点顺序和内容映射
            sections = root.findall('.//cda:component/cda:section', ns)

            actual_section_names = []
            content_errors = []

            for idx, section in enumerate(sections):
                # 获取 section 中的 observation/code 元素（DE 编码）
                obs_code = section.find('.//cda:observation/cda:code', ns)
                if obs_code is not None:
                    de_name = obs_code.get("displayName")
                    actual_section_names.append(de_name)

                    # 验证内容映射
                    value_elem = section.find('.//cda:observation/cda:value', ns)
                    if value_elem is not None:
                        expected_content = f"测试内容 {idx + 1}"
                        if value_elem.text != expected_content:
                            content_errors.append(
                                f"节点 {de_name} 内容错位: {value_elem.text} != {expected_content}"
                            )

            # 检查节点顺序（使用 DE 名称）
            if actual_section_names == expected["de_names"]:
                result["section_order_ok"] = True
            else:
                result["errors"].append("节点顺序不匹配")
                result["errors"].append(f"预期: {expected['de_names']}")
                result["errors"].append(f"实际: {actual_section_names}")

            # 检查内容映射
            if not content_errors:
                result["content_mapping_ok"] = True
            else:
                result["errors"].extend(content_errors)

            result["xml_ok"] = (result["title_ok"] and result["code_ok"] and
                                result["section_order_ok"] and result["content_mapping_ok"])

        except ET.ParseError as e:
            result["errors"].append(f"XML 解析失败: {e}")

    except requests.RequestException as e:
        result["errors"].append(f"请求失败: {e}")
    except Exception as e:
        result["errors"].append(f"异常: {e}")

    return result


def run_all_tests():
    """运行所有测试"""
    print("=" * 80)
    print("病历类型保存功能测试报告")
    print("=" * 80)
    print()

    all_passed = True
    passed_count = 0
    failed_count = 0

    for template_id, expected in EXPECTED_TEMPLATES.items():
        print(f"【{expected['name']}】({template_id})")

        # 1. 验证后端配置
        config_result = verify_template_config(template_id)
        if config_result["config_ok"]:
            print(f"  ✅ 后端配置: {expected['section_count']} 节点, 顺序正确")
        else:
            print(f"  ❌ 后端配置: 验证失败")
            for error in config_result["errors"]:
                print(f"     - {error}")
            all_passed = False

        # 2. 验证 XML 生成
        xml_result = verify_xml_generation(template_id)

        if xml_result["title_ok"]:
            print(f"  ✅ XML title: {expected['name']}")
        else:
            print(f"  ❌ XML title 验证失败")

        if xml_result["code_ok"]:
            print(f"  ✅ XML code: {expected['code']}")
        else:
            print(f"  ❌ XML code 验证失败")

        if xml_result["section_order_ok"]:
            print(f"  ✅ Section 节点顺序与配置一致")
        else:
            print(f"  ❌ Section 节点顺序验证失败")

        if xml_result["content_mapping_ok"]:
            print(f"  ✅ 内容映射正确")
        else:
            print(f"  ❌ 内容映射验证失败")

        # 显示错误详情
        if xml_result["errors"]:
            for error in xml_result["errors"]:
                print(f"     - {error}")

        # 统计结果
        if config_result["config_ok"] and xml_result["xml_ok"]:
            passed_count += 1
        else:
            failed_count += 1
            all_passed = False

        print()

    # 总结
    print("=" * 80)
    print("总结")
    print("=" * 80)
    print(f"通过: {passed_count}/10")
    print(f"失败: {failed_count}/10")
    print()

    if all_passed:
        print("✅ 所有测试通过")
        return 0
    else:
        print("❌ 部分测试失败，请检查上述错误详情")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(run_all_tests())








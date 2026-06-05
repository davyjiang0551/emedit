from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any
from datetime import datetime
import os
import uuid
import json
from functools import lru_cache

router = APIRouter(prefix="/xml", tags=["xml"])

TEST_XML_DIR = os.path.join(os.path.dirname(__file__), "../../../testXML")
TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), "../../config/emr_templates.json")


@lru_cache(maxsize=1)
def _load_templates() -> dict:
    """加载病历模板配置"""
    with open(TEMPLATES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_template_sections(template_id: str) -> list[dict]:
    """获取指定模板的节点配置，按 order 字段排序"""
    templates = _load_templates()
    for tpl in templates.get("templates", []):
        if tpl["id"] == template_id:
            return sorted(tpl["sections"], key=lambda s: s.get("order", 999))
    return []


# 完整的节点名称到 LOINC 元数据映射（支持所有42种节点）
SECTION_METADATA = {
    "过敏史": {"loinc": "48765-2", "loinc_name": "Allergies adverse reactions alerts", "de_code": "DE02.10.022.00", "de_name": "过敏史"},
    "主诉": {"loinc": "10154-3", "loinc_name": "CHIEF COMPLAINT", "de_code": "DE04.01.119.00", "de_name": "主诉"},
    "现病史": {"loinc": "10164-2", "loinc_name": "HISTORY OF PRESENT ILLNESS", "de_code": "DE02.10.071.00", "de_name": "现病史"},
    "既往史": {"loinc": "11348-0", "loinc_name": "HISTORY OF PAST ILLNESS", "de_code": "DE02.10.099.00", "de_name": "既往史"},
    "预防接种史": {"loinc": "11369-6", "loinc_name": "HISTORY OF IMMUNIZATIONS", "de_code": "DE02.10.101.00", "de_name": "预防接种史"},
    "输血史": {"loinc": "56836-0", "loinc_name": "History of blood transfusion", "de_code": "DE02.10.100.00", "de_name": "输血史"},
    "个人史": {"loinc": "29762-2", "loinc_name": "Social history", "de_code": "DE02.10.097.00", "de_name": "个人史"},
    "月经史": {"loinc": "49033-4", "loinc_name": "Menstrual History", "de_code": "DE02.10.098.00", "de_name": "月经史"},
    "家族史": {"loinc": "10157-6", "loinc_name": "HISTORY OF FAMILY MEMBER DISEASES", "de_code": "DE02.10.103.00", "de_name": "家族史"},
    "生命体征": {"loinc": "8716-3", "loinc_name": "VITAL SIGNS", "de_code": "DE04.10.188.00", "de_name": "生命体征"},
    "体格检查": {"loinc": "29545-1", "loinc_name": "PHYSICAL EXAMINATION", "de_code": "DE04.10.258.00", "de_name": "体格检查"},
    "辅助检查": {"loinc": "30954-2", "loinc_name": "STUDIES SUMMARY", "de_code": "DE04.30.009.00", "de_name": "辅助检查结果"},
    "诊断": {"loinc": "29548-5", "loinc_name": "Diagnosis", "de_code": "DE05.01.025.00", "de_name": "诊断名称"},
    "初步诊断": {"loinc": "11450-4", "loinc_name": "PROBLEM LIST", "de_code": "DE05.01.024.00", "de_name": "初步诊断"},
    "入院诊断": {"loinc": "46241-6", "loinc_name": "HOSPITAL ADMISSION DX", "de_code": "DE05.01.024.00", "de_name": "入院诊断"},
    "出院诊断": {"loinc": "11535-2", "loinc_name": "Discharge Diagnosis", "de_code": "DE05.01.024.00", "de_name": "出院诊断"},
    "目前诊断": {"loinc": "29548-5", "loinc_name": "Diagnosis", "de_code": "DE05.01.024.00", "de_name": "目前诊断"},
    "诊断列表": {"loinc": "11450-4", "loinc_name": "Problem list", "de_code": "DE05.01.024.00", "de_name": "诊断列表"},
    "出院主要诊断": {"loinc": "11535-2", "loinc_name": "HOSPITAL DISCHARGE DX", "de_code": "DE05.01.024.00", "de_name": "出院主要诊断"},
    "处理意见": {"loinc": "18776-5", "loinc_name": "TREATMENT PLAN", "de_code": "DE06.00.300.00", "de_name": "治则治法"},
    "诊疗计划": {"loinc": "18776-5", "loinc_name": "TREATMENT PLAN", "de_code": "DE06.00.300.00", "de_name": "诊疗计划"},
    "处理医嘱": {"loinc": "46209-3", "loinc_name": "Provider Orders", "de_code": "DE06.00.286.00", "de_name": "医嘱内容"},
    "医嘱内容": {"loinc": "46209-3", "loinc_name": "Provider Orders", "de_code": "DE06.00.286.00", "de_name": "医嘱内容"},
    "出院医嘱": {"loinc": "46209-3", "loinc_name": "Provider Orders", "de_code": "DE06.00.287.00", "de_name": "出院医嘱"},
    "用药情况": {"loinc": "10160-0", "loinc_name": "HISTORY OF MEDICATION USE", "de_code": "DE08.50.022.00", "de_name": "用药情况"},
    "病情变化": {"loinc": "11450-4", "loinc_name": "PROBLEM LIST", "de_code": "DE05.10.148.00", "de_name": "病情变化"},
    "查房记录": {"loinc": "51848-0", "loinc_name": "Assessment note", "de_code": "DE06.00.018.00", "de_name": "查房记录"},
    "住院经过": {"loinc": "8648-8", "loinc_name": "Hospital Course", "de_code": "DE06.00.195.00", "de_name": "住院经过"},
    "住院病程": {"loinc": "8648-8", "loinc_name": "Hospital Course", "de_code": "DE06.00.195.00", "de_name": "住院病程"},
    "诊疗经过": {"loinc": "8648-8", "loinc_name": "Hospital Course", "de_code": "DE06.00.296.00", "de_name": "诊疗经过"},
    "入院情况": {"loinc": "10164-2", "loinc_name": "HISTORY OF PRESENT ILLNESS", "de_code": "DE05.10.148.00", "de_name": "入院情况"},
    "目前情况": {"loinc": "10164-2", "loinc_name": "PROBLEM LIST", "de_code": "DE05.10.148.00", "de_name": "目前情况"},
    "出院情况": {"loinc": "8648-8", "loinc_name": "Hospital Course", "de_code": "DE06.00.193.00", "de_name": "出院情况"},
    "接班诊疗计划": {"loinc": "18776-5", "loinc_name": "TREATMENT PLAN", "de_code": "DE06.00.300.00", "de_name": "接班诊疗计划"},
    "主要诊断": {"loinc": "11450-4", "loinc_name": "PROBLEM LIST", "de_code": "DE05.01.025.00", "de_name": "主要诊断"},
    "问题列表": {"loinc": "11450-4", "loinc_name": "PROBLEM LIST", "de_code": "DE05.01.025.00", "de_name": "问题列表"},
    "手术史": {"loinc": "47519-4", "loinc_name": "HISTORY OF PROCEDURES", "de_code": "DE02.10.061.00", "de_name": "手术史"},
    "手术记录": {"loinc": "11504-8", "loinc_name": "Surgical operation note", "de_code": "DE06.00.094.00", "de_name": "手术记录"},
    "转诊原因": {"loinc": "42349-1", "loinc_name": "REASON FOR REFERRAL", "de_code": "DE05.10.172.00", "de_name": "转诊原因"},
    "住院史": {"loinc": "11336-5", "loinc_name": "HISTORY OF HOSPITALIZATIONS", "de_code": "DE02.10.090.00", "de_name": "住院史"},
    "行政信息": {"loinc": "", "loinc_name": "Administrative", "de_code": "DE09.00.000.00", "de_name": "行政管理"},
    "费用信息": {"loinc": "48768-6", "loinc_name": "PAYMENT SOURCES", "de_code": "DE09.00.050.00", "de_name": "费用信息"},
}


def extract_sections(doc_json: dict) -> dict[str, str]:
    """从 Tiptap prefixedParagraph JSON 中提取各节点文本内容"""
    sections: dict[str, str] = {}
    for node in doc_json.get("content", []):
        if node.get("type") == "prefixedParagraph":
            # prefix 形如 "主诉：", 去掉末尾冒号得到 key
            prefix: str = node.get("attrs", {}).get("prefix", "")
            key = prefix.rstrip("：:").strip()
            # 遍历 content 数组，提取所有 text 节点的内容
            text = "".join(
                c.get("text", "") for c in node.get("content", []) if c.get("type") == "text"
            ).strip()
            if key:
                sections[key] = text if text else ""
    return sections


def build_raw_xml(tiptap_json: dict, template_id: str, created_at: str) -> str:
    """将 Tiptap 原始 JSON 序列化为 XML 格式（保留完整编辑器结构）"""
    import xml.sax.saxutils as saxutils

    def node_to_xml(node: dict, indent: int = 2) -> str:
        pad = " " * indent
        node_type = node.get("type", "unknown")
        attrs = node.get("attrs", {})
        attr_str = "".join(f' {k}="{saxutils.escape(str(v))}"' for k, v in attrs.items() if v is not None)
        children = node.get("content", [])
        text = node.get("text", "")

        if text:
            return f"{pad}<{node_type}{attr_str}>{saxutils.escape(text)}</{node_type}>"
        if not children:
            return f"{pad}<{node_type}{attr_str}/>"

        inner = "\n".join(node_to_xml(c, indent + 2) for c in children)
        return f"{pad}<{node_type}{attr_str}>\n{inner}\n{pad}</{node_type}>"

    doc_xml = node_to_xml(tiptap_json, indent=2)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<emEditDocument templateId="{template_id}" createdAt="{created_at}">
{doc_xml}
</emEditDocument>"""


def build_cda_xml(
    sections: dict[str, str],
    doc_id: str,
    created_at: str,
    template_id: str = "outpatient",
    patient_name: str = "NA",
    patient_gender: str = "未知的性别",
    patient_age: str = "0",
    encounter_id: str = "NA",
    department: str = "NA",
    doctor_name: str = "NA"
) -> str:
    """将病历内容构建为符合 HL7 CDA 规范的完整 XML 文档（按模板配置顺序）"""

    # 获取模板配置
    templates = _load_templates()
    template_info = None
    for tpl in templates.get("templates", []):
        if tpl["id"] == template_id:
            template_info = tpl
            break

    # 如果模板未找到，使用默认信息
    if not template_info:
        template_info = {"name": "电子病历", "code": "C0000"}

    doc_title = template_info["name"]
    doc_code = template_info["code"]

    # 获取模板配置的节点顺序
    template_sections = _get_template_sections(template_id)

    # 构建各个 section 的 component 节点（按模板配置顺序）
    components = []
    if template_sections:
        # 按模板配置顺序遍历
        for sec in template_sections:
            section_name = sec["displayName"]
            meta = SECTION_METADATA.get(section_name)
            if not meta:
                # 节点元数据缺失，跳过
                continue

            content = sections.get(section_name, "")
            if not content:
                content = "NA"

            components.append(f"""      <component>
        <section>
          <code code="{meta['loinc']}" codeSystem="2.16.840.1.113883.6.1" codeSystemName="LOINC" displayName="{meta['loinc_name']}"/>
          <text/>
          <entry>
            <observation classCode="OBS" moodCode="EVN">
              <code code="{meta['de_code']}" codeSystem="2.16.156.10011.2.2.1" codeSystemName="卫生信息数据元目录" displayName="{meta['de_name']}"/>
              <value xsi:type="ST">{content}</value>
            </observation>
          </entry>
        </section>
      </component>""")
    else:
        # 模板配置未找到，降级为按 sections 字典原始顺序输出
        for section_name, content in sections.items():
            meta = SECTION_METADATA.get(section_name)
            if not meta:
                continue
            if not content:
                content = "NA"

            components.append(f"""      <component>
        <section>
          <code code="{meta['loinc']}" codeSystem="2.16.840.1.113883.6.1" codeSystemName="LOINC" displayName="{meta['loinc_name']}"/>
          <text/>
          <entry>
            <observation classCode="OBS" moodCode="EVN">
              <code code="{meta['de_code']}" codeSystem="2.16.156.10011.2.2.1" codeSystemName="卫生信息数据元目录" displayName="{meta['de_name']}"/>
              <value xsi:type="ST">{content}</value>
            </observation>
          </entry>
        </section>
      </component>""")

    # 性别映射（GB/T 2261.1）
    gender_code_map = {
        "男": ("1", "男性"),
        "女": ("2", "女性"),
        "未知的性别": ("0", "未知的性别"),
    }
    gender_code, gender_display = gender_code_map.get(patient_gender, ("0", "未知的性别"))

    # 计算出生日期（粗略估算）
    try:
        age_num = int(patient_age)
        birth_year = int(created_at[:4]) - age_num
        birth_time = f"{birth_year}0101"
    except (ValueError, IndexError):
        birth_time = "19000101"

    # 完整的 HL7 CDA 文档结构（参照典型门诊病历.xml）
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<ClinicalDocument xmlns="urn:hl7-org:v3" xmlns:mif="urn:hl7-org:v3/mif" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <realmCode code="CN"/>
  <typeId extension="POCD_MT000040" root="2.16.840.1.113883.1.3"/>
  <templateId root="2.16.156.10011.2.1.1.22"/>
  <id extension="{doc_id}" root="2.16.156.10011.1.1"/>
  <code code="{doc_code}" codeSystem="2.16.156.10011.2.4" codeSystemName="卫生信息共享文档规范编码体系"/>
  <title>{doc_title}</title>
  <effectiveTime value="{created_at}"/>
  <confidentialityCode code="N" codeSystem="2.16.840.1.113883.5.25" codeSystemName="Confidentiality" displayName="正常访问保密级别"/>
  <languageCode code="zh-CN"/>
  <setId/>
  <versionNumber/>
  <recordTarget contextControlCode="OP" typeCode="RCT">
    <patientRole classCode="PAT">
      <id extension="{encounter_id}" root="2.16.156.10011.1.11"/>
      <id extension="{patient_age}" root="2.16.156.10011.1.24"/>
      <patient classCode="PSN" determinerCode="INSTANCE">
        <id extension="{patient_name}" root="2.16.156.10011.1.3"/>
        <name>{patient_name}</name>
        <administrativeGenderCode code="{gender_code}" codeSystem="2.16.156.10011.2.3.3.4" codeSystemName="生理性别代码表(GB/T 2261.1)" displayName="{gender_display}"/>
        <birthTime value="{birth_time}"/>
        <age unit="岁" value="{patient_age}"/>
      </patient>
      <providerOrganization>
        <id root="2.16.156.10011.1.26"/>
        <name>{department}</name>
        <asOrganizationPartOf>
          <wholeOrganization>
            <id extension="{encounter_id}" root="2.16.156.10011.1.5"/>
            <name>{department}</name>
          </wholeOrganization>
        </asOrganizationPartOf>
      </providerOrganization>
    </patientRole>
  </recordTarget>
  <author contextControlCode="OP" typeCode="AUT">
    <time value="{created_at}"/>
    <assignedAuthor classCode="ASSIGNED">
      <id extension="{doctor_name}" root="2.16.156.10011.1.7"/>
      <assignedPerson>
        <name>{doctor_name}</name>
      </assignedPerson>
    </assignedAuthor>
  </author>
  <custodian typeCode="CST">
    <assignedCustodian classCode="ASSIGNED">
      <representedCustodianOrganization classCode="ORG" determinerCode="INSTANCE">
        <id extension="{encounter_id}" root="2.16.156.10011.1.5"/>
        <name>{department}</name>
      </representedCustodianOrganization>
    </assignedCustodian>
  </custodian>
  <legalAuthenticator>
    <time/>
    <signatureCode/>
    <assignedEntity>
      <id extension="{doctor_name}" root="2.16.156.10011.1.4"/>
      <code displayName="责任医生"/>
      <assignedPerson>
        <name>{doctor_name}</name>
      </assignedPerson>
    </assignedEntity>
  </legalAuthenticator>
  <relatedDocument typeCode="RPLC">
    <parentDocument>
      <id/>
      <setId/>
      <versionNumber/>
    </parentDocument>
  </relatedDocument>
  <component>
    <structuredBody>
{chr(10).join(components)}
    </structuredBody>
  </component>
</ClinicalDocument>"""


@router.get("/load")
async def load_xml(template_id: str = "outpatient"):
    file_path = os.path.join(TEST_XML_DIR, f"{template_id}.xml")
    if not os.path.exists(file_path):
        return {"exists": False, "content": ""}
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    return {"exists": True, "content": content}


class SaveXmlRequest(BaseModel):
    content: dict[str, Any]
    doc_id: str = ""
    template_id: str = "outpatient"
    patient_name: str = "NA"
    patient_gender: str = "未知的性别"
    patient_age: str = "0"
    encounter_id: str = "NA"
    department: str = "NA"
    doctor_name: str = "NA"


@router.post("/save")
async def save_xml(req: SaveXmlRequest):
    sections = extract_sections(req.content)
    doc_id = req.doc_id or str(uuid.uuid4()).replace("-", "")[:20]
    created_at = datetime.now().strftime("%Y%m%d%H%M%S")
    template_id = req.template_id or "outpatient"

    os.makedirs(TEST_XML_DIR, exist_ok=True)

    # 文件1：HL7 CDA 格式 XML（{template_id}.xml）— 按模板配置顺序生成
    xml_content = build_cda_xml(
        sections,
        doc_id,
        created_at,
        template_id,
        req.patient_name,
        req.patient_gender,
        req.patient_age,
        req.encounter_id,
        req.department,
        req.doctor_name,
    )
    cda_path = os.path.join(TEST_XML_DIR, f"{template_id}.xml")
    with open(cda_path, "w", encoding="utf-8") as f:
        f.write(xml_content)

    # 文件2：Tiptap 原始 JSON 格式 XML（{template_id}_raw.xml）
    raw_xml = build_raw_xml(req.content, template_id, created_at)
    raw_path = os.path.join(TEST_XML_DIR, f"{template_id}_raw.xml")
    with open(raw_path, "w", encoding="utf-8") as f:
        f.write(raw_xml)

    return {
        "success": True,
        "cda_path": cda_path,
        "raw_path": raw_path,
        "sections": sections,
    }

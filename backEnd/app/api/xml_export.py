from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any
from datetime import datetime
import os
import uuid

router = APIRouter(prefix="/xml", tags=["xml"])

TEST_XML_DIR = os.path.join(os.path.dirname(__file__), "../../../testXML")

# 节点名称到 LOINC 和数据元代码的映射（基于 HL7 CDA 门诊病历规范）
SECTION_MAP = {
    "过敏史": {
        "loinc": "48765-2",
        "loinc_name": "Allergies adverse reactions alerts",
        "de_code": "DE02.10.022.00",
        "de_name": "过敏史",
    },
    "主诉": {
        "loinc": "10154-3",
        "loinc_name": "CHIEF COMPLAINT",
        "de_code": "DE04.01.119.00",
        "de_name": "主诉",
    },
    "现病史": {
        "loinc": "10164-2",
        "loinc_name": "HISTORY OF PRESENT ILLNESS",
        "de_code": "DE02.10.071.00",
        "de_name": "现病史",
    },
    "既往史": {
        "loinc": "11348-0",
        "loinc_name": "HISTORY OF PAST ILLNESS",
        "de_code": "DE02.10.099.00",
        "de_name": "既往史",
    },
    "体格检查": {
        "loinc": "29545-1",
        "loinc_name": "PHYSICAL EXAMINATION",
        "de_code": "DE04.10.258.00",
        "de_name": "体格检查",
    },
    "辅助检查": {
        "loinc": "30954-2",
        "loinc_name": "STUDIES SUMMARY",
        "de_code": "DE04.30.009.00",
        "de_name": "辅助检查结果",
    },
    "诊断": {
        "loinc": "29548-5",
        "loinc_name": "Diagnosis",
        "de_code": "DE05.01.025.00",
        "de_name": "诊断名称",
    },
    "处理意见": {
        "loinc": "18776-5",
        "loinc_name": "TREATMENT PLAN",
        "de_code": "DE06.00.300.00",
        "de_name": "治则治法",
    },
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


def build_cda_xml(sections: dict[str, str], doc_id: str, created_at: str) -> str:
    """将病历内容构建为符合 HL7 CDA 规范的完整 XML 文档"""

    # 构建各个 section 的 component 节点
    components = []
    for section_name, meta in SECTION_MAP.items():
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

    # 完整的 HL7 CDA 文档结构（参照典型门诊病历.xml）
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<ClinicalDocument xmlns="urn:hl7-org:v3" xmlns:mif="urn:hl7-org:v3/mif" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <realmCode code="CN"/>
  <typeId extension="POCD_MT000040" root="2.16.840.1.113883.1.3"/>
  <templateId root="2.16.156.10011.2.1.1.22"/>
  <id extension="{doc_id}" root="2.16.156.10011.1.1"/>
  <code code="C0002" codeSystem="2.16.156.10011.2.4" codeSystemName="卫生信息共享文档规范编码体系"/>
  <title>门(急)诊病历</title>
  <effectiveTime value="{created_at}"/>
  <confidentialityCode code="N" codeSystem="2.16.840.1.113883.5.25" codeSystemName="Confidentiality" displayName="正常访问保密级别"/>
  <languageCode code="zh-CN"/>
  <setId/>
  <versionNumber/>
  <recordTarget contextControlCode="OP" typeCode="RCT">
    <patientRole classCode="PAT">
      <id extension="NA" root="2.16.156.10011.1.11"/>
      <id extension="0" root="2.16.156.10011.1.24"/>
      <patient classCode="PSN" determinerCode="INSTANCE">
        <id extension="NA" root="2.16.156.10011.1.3"/>
        <name>NA</name>
        <administrativeGenderCode code="0" codeSystem="2.16.156.10011.2.3.3.4" codeSystemName="生理性别代码表(GB/T 2261.1)" displayName="未知的性别"/>
        <birthTime value="19000101"/>
        <age unit="岁" value="0"/>
      </patient>
      <providerOrganization>
        <id root="2.16.156.10011.1.26"/>
        <name>NA</name>
        <asOrganizationPartOf>
          <wholeOrganization>
            <id extension="NA" root="2.16.156.10011.1.5"/>
            <name>NA</name>
          </wholeOrganization>
        </asOrganizationPartOf>
      </providerOrganization>
    </patientRole>
  </recordTarget>
  <author contextControlCode="OP" typeCode="AUT">
    <time value="{created_at}"/>
    <assignedAuthor classCode="ASSIGNED">
      <id extension="NA" root="2.16.156.10011.1.7"/>
      <assignedPerson>
        <name>NA</name>
      </assignedPerson>
    </assignedAuthor>
  </author>
  <custodian typeCode="CST">
    <assignedCustodian classCode="ASSIGNED">
      <representedCustodianOrganization classCode="ORG" determinerCode="INSTANCE">
        <id extension="NA" root="2.16.156.10011.1.5"/>
        <name>NA</name>
      </representedCustodianOrganization>
    </assignedCustodian>
  </custodian>
  <legalAuthenticator>
    <time/>
    <signatureCode/>
    <assignedEntity>
      <id extension="NA" root="2.16.156.10011.1.4"/>
      <code displayName="责任医生"/>
      <assignedPerson>
        <name>NA</name>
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


@router.post("/save")
async def save_xml(req: SaveXmlRequest):
    sections = extract_sections(req.content)
    doc_id = req.doc_id or str(uuid.uuid4()).replace("-", "")[:20]
    created_at = datetime.now().strftime("%Y%m%d%H%M%S")
    template_id = req.template_id or "outpatient"

    os.makedirs(TEST_XML_DIR, exist_ok=True)

    # 文件1：HL7 CDA 格式 XML（{template_id}.xml）
    xml_content = build_cda_xml(sections, doc_id, created_at)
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

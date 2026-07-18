"""解析器：简历与职位描述的结构化抽取。"""

from resume_forge.parsers.resume_parser import ResumeParser
from resume_forge.parsers.jd_parser import JDParser

__all__ = ["ResumeParser", "JDParser"]

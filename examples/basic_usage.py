"""
基础用法示例
============

最简单的调用方式：一行代码完成简历定制。

运行前请确保：
1. 已安装依赖: pip install -r requirements.txt
2. 已配置 .env (cp .env.example .env 并填入 API Key)
3. 准备好简历 .docx 文件

运行: python examples/basic_usage.py
"""

from pathlib import Path

from resume_forge import ResumeForge


def main():
    # 1. 初始化引擎（自动读取 .env 配置）
    forge = ResumeForge()

    # 2. 准备输入
    resume_path = "my_resume.docx"          # 你的简历
    jd_text = Path("job_description.txt").read_text(encoding="utf-8")  # 职位描述

    # 3. 一键定制
    result = forge.tailor(resume_path, jd_text)

    # 4. 查看结果
    print(f"\n匹配度提升: {result.match_report_before.overall_score:.1f} "
          f"→ {result.match_report_after.overall_score:.1f}")
    print(f"优化轮数: {result.iterations}")
    print(f"最终等级: {result.match_report_after.grade}")

    # 5. 导出匹配报告
    report_path = forge.save_report(result)
    print(f"匹配报告已保存: {report_path}")


if __name__ == "__main__":
    main()

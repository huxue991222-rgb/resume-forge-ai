# 🤝 贡献指南

感谢你对 ResumeForge AI 的关注！欢迎提交 Issue 和 Pull Request。

---

## 开发环境搭建

```bash
git clone https://github.com/yourname/resume-forge-ai.git
cd resume-forge-ai

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

make dev    # 安装开发依赖
```

---

## 开发工作流

1. **Fork** 仓库并创建分支：
   ```bash
   git checkout -b feature/your-feature
   ```

2. **编码**：遵循现有代码风格（Ruff 已配置）

3. **测试**：
   ```bash
   make test
   make lint
   ```

4. **提交**：使用清晰的 commit message
   ```bash
   git commit -m "feat: 添加新的简历主题"
   ```

5. **PR**：提交 Pull Request 并描述改动

---

## 代码规范

- Python ≥ 3.10，使用类型注解
- 遵循 [PEP 8](https://peps.python.org/pep-0008/)（Ruff 自动检查）
- 公共函数需有 docstring
- 新功能需附带单元测试

---

## 贡献方向

- 🎨 新增简历主题
- 🔌 支持更多 LLM 服务商
- 🌍 多语言简历支持
- 📊 新的评分维度
- 🧪 完善测试覆盖
- 📝 文档改进

---

## 项目结构

详见 [架构文档](docs/architecture.md) 与 [README](README.md)。

---

## License

提交的贡献将遵循 [MIT License](LICENSE)。

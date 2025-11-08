# Lumoscribe AI CI/CD管控手册

## 概述

本手册详细说明了Lumoscribe AI项目的持续集成和持续部署（CI/CD）流程，确保代码质量和部署安全。

## 项目信息

- **项目名称**: Lumoscribe AI
- **项目类型**: AI驱动的文档生成系统
- **开发模式**: 单人开发
- **版本控制**: Gitee
- **部署方式**: 本地化部署，离线运行

## 目录结构

```
.
├── deployments/        # 部署配置
│   └── scripts/       # 部署脚本
├── docs/              # 技术文档
├── monitoring/        # 监控配置
├── pipelines/         # CI/CD配置
│   └── .gitee/        # Gitee CI/CD配置
├── requirements.txt   # 依赖包配置
├── environment.yml    # 环境配置
├── README.md         # 项目说明
└── .gitignore        # Git忽略文件
```

## 分支策略

### 主要分支

- **main**: 生产环境代码，保持稳定
- **develop**: 开发集成分支，日常开发基础
- **feature/\***: 功能开发分支
- **release/\***: 发布准备分支
- **hotfix/\***: 紧急修复分支

### 分支管理流程

```mermaid
graph LR
    A[main] --> B[develop]
    B --> C[feature/*]
    C --> B
    B --> D[release/*]
    D --> A
    A --> E[hotfix/*]
    E --> A
```

## CI/CD流程

### 1. 持续集成（CI）

#### 触发条件
- 代码推送到任何分支
- Pull Request创建

#### CI流水线步骤

1. **代码质量检查**（已迁移至Kilo Code插件）
   - **说明**: 代码格式化和质量检查现在由Kilo Code插件在开发者本地完成
   - **优势**: 开发者提交前即时反馈，提高代码质量
   - **CI中保留**: 依赖安装验证和工具可用性检查

2. **单元测试**
   - 运行单元测试
   - 生成测试覆盖率报告
   - 上传测试报告

3. **安全扫描**
   - 依赖包漏洞扫描（safety）
   - 代码安全扫描（bandit）
   - **新增**: Kilo Code安全规则检查（导入安全、硬编码密码等）

4. **构建Python包**
   - 构建wheel包
   - 上传构建产物

5. **文档验证**
   - 文档格式检查
   - 文档链接检查

### 2. 持续部署（CD）

#### 触发条件
- CI流水线成功完成
- 代码推送到main分支

#### CD流水线步骤

1. **测试环境部署**
   - 部署到测试环境
   - 运行集成测试

2. **生产环境部署**
   - 部署前健康检查
   - 部署到生产环境
   - 部署后验证
   - 更新部署记录

3. **文档部署**
   - 构建文档网站
   - 部署到文档服务器
   - 验证文档部署

## 质量门禁

### 代码质量门禁

```yaml
quality_gates:
  code_coverage:
    minimum: 75%
    target: 85%
  
  code_quality:
    max_complexity: 12
    max_duplicated_lines: 5%
    # 代码质量检查现在由Kilo Code插件在本地完成
  
  security_scan:
    max_high_vulnerabilities: 0
    max_medium_vulnerabilities: 10
    # 新增Kilo Code安全规则检查

  performance_test:
    max_response_time: 3s
    max_memory_usage: 1GB
```

### 自动化规则

- 代码覆盖率低于75%时，CI流水线失败
- 发现高危安全漏洞时，CI流水线失败
- 单元测试失败时，CI流水线失败
- 部署后验证失败时，自动回滚
- **新增**: Kilo Code安全规则检查失败时，CI流水线失败

## 环境配置

### 开发环境

- **用途**: 日常开发测试
- **部署策略**: 自动部署
- **数据**: 模拟数据
- **访问权限**: 开发者

### 测试环境

- **用途**: 集成测试
- **部署策略**: 自动部署
- **数据**: 测试数据
- **访问权限**: 开发者

### 生产环境

- **用途**: 正式运行
- **部署策略**: 手动触发
- **数据**: 真实数据
- **访问权限**: 开发者
- **安全要求**: 生产环境部署需要手动审批

## 监控和告警

### 监控指标

```yaml
monitoring:
  essential_metrics:
    - service_health: 服务健康状态
    - error_rate: 错误率
    - resource_usage: 资源使用率
    - response_time: 响应时间
```

### 告警规则

```yaml
alerting:
  critical:
    - service_down: 服务宕机
    - error_rate > 10%: 错误率过高
    - response_time > 5s: 响应时间过长
  
  warning:
    - memory_usage > 85%: 内存使用过高
    - disk_usage > 90%: 磁盘空间不足
```

## 安全策略

### 代码安全

- 每次提交进行代码扫描
- 定期更新依赖包
- 每日安全漏洞扫描

### 部署安全

- 生产环境部署需要手动审批
- 部署前后进行健康检查
- 自动回滚机制

### 数据安全

- 敏感配置使用环境变量
- 定期备份重要数据
- 数据脱敏处理

## 配置管理

### 环境配置文件

```yaml
config_management:
  base_config:          # 基础配置
    - database_connections
    - logging_settings
    - service_ports
  
  env_config:           # 环境特定配置
    dev: ./config/dev.yaml
    test: ./config/test.yaml
    prod: ./config/prod.yaml
  
  local_config:         # 本地开发配置
    - local_overrides.yaml
    - .env.local
```

### 配置版本控制

- 所有配置文件纳入版本控制
- 环境特定配置分离
- 敏感信息不提交到仓库

## 部署脚本

### 部署流程

```bash
# 1. 检出代码
git checkout main
git pull origin main

# 2. 安装依赖
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. 运行服务
# 当前项目为文档生成平台，具体服务启动请参考实际部署脚本

# 4. 验证部署
curl http://localhost:8080/health
```

### 回滚流程

```bash
# 1. 停止当前服务
# 停止相关进程

# 2. 回滚到上一个版本
git checkout HEAD~1
git pull origin main

# 3. 重新部署
./deploy.sh
```

## 最佳实践

### Kilo Code插件集成

#### 安装和配置

```bash
# 1. 安装Kilo Code插件
# 在VSCode中搜索并安装Kilo Code插件

# 2. 配置插件
# 插件会自动读取项目中的.vscode/kilocode/配置

# 3. 安装预提交钩子
pre-commit install
```

#### 插件功能

- **代码格式化**: 自动使用black格式化代码
- **质量检查**: 实时检查flake8规则
- **类型检查**: 集成mypy类型检查
- **安全检查**: 检测危险导入、硬编码密码等
- **许可证合规**: 检查依赖包许可证兼容性

#### 开发流程

```mermaid
graph LR
    A[编写代码] --> B[Kilo Code插件检查]
    B --> C[格式化 + 质量检查 + 安全检查]
    C --> D[提交到Git]
    D --> E[CI流水线]
    E --> F[单元测试 + 集成测试 + 部署]
    
    style B fill:#e1f5fe
    style E fill:#f3e5f5
```

### 代码提交规范

- 提交信息格式：`[类型]: 描述`
- 示例：`feat: 添加RAG服务基础功能`
- 示例：`fix: 修复OCR服务内存泄漏`

### 测试规范

- 新功能必须包含单元测试
- 测试覆盖率不低于75%
- 定期运行集成测试

### 部署规范

- 生产环境部署前进行充分测试
- 部署时通知相关方
- 部署后立即验证功能

## 故障处理

### 常见问题

1. **CI流水线失败**
   - 检查代码质量报告
   - 修复代码质量问题
   - 重新触发CI流水线

2. **部署失败**
   - 检查部署日志
   - 验证环境配置
   - 执行回滚操作

3. **服务异常**
   - 检查监控指标
   - 查看应用日志
   - 重启相关服务

### 联系方式

- **问题反馈**: 在Gitee上创建Issue
- **紧急联系**: 通过内部通讯工具联系开发者
- **文档更新**: 定期更新本手册

## 附录

### 工具列表

| 工具 | 用途 | 版本 |
|------|------|------|
| Gitee | 代码仓库 | 最新 |
| Python | 编程语言 | 3.11 |
| Ansible | 部署工具 | 最新 |
| MkDocs | 文档生成 | 最新 |

### 参考文档

- [Gitee CI/CD文档](https://gitee.com/help)
- [Python最佳实践](https://www.python.org/doc/)
- [Ansible官方文档](https://docs.ansible.com/)
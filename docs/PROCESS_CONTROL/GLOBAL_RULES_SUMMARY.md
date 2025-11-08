# 全局文档控制规则总结

## 🎯 规则建立背景

在项目初期，我们将过程控制文档（如 PROJECT_TODOS.md）错误地创建在了主代码仓库中。为了避免类似问题再次发生，我们建立了全局规则来规范文档和代码的存放位置。

## 📋 建立的目录结构

### 📁 文档目录 (docs/)
- **PROCESS_CONTROL/** - 过程控制文档（私有）
- **TEST_VERIFICATION/** - 测试验证文档（私有）
- **核心文档体系/** - 公开的技术文档
- **详细设计文档体系/** - 公开的设计文档
- **开发与运维/** - 公开的开发运维文档
- **ARCHIVE/** - 归档文档
- **导航文件/** - 导航文档

### 📁 开发运维目录 (devops/)
- **process-control/** - 过程控制脚本和工具（私有）
- **test-verification/** - 测试验证工具和脚本（私有）

## 🔧 全局规则配置

### kilocode/config.json
添加了 `global_document_control` 规则：
- **优先级**: 110 (最高优先级)
- **监控文件类型**: *.md, *.txt, *.py, *.sh, *.yml, *.yaml
- **受限路径**: docs/, services/, lumoscribe/, monitoring/, pipelines/, deployments/
- **允许路径**: docs/PROCESS_CONTROL/, docs/TEST_VERIFICATION/, devops/process-control/, devops/test-verification/

### kilocode/mcp.json
配置了多个MCP服务器：
- **task-update-monitor**: 任务更新监控（优先级105）
- **global-document-control**: 全局文档控制（优先级110）← 最高优先级
- **author-replacement**: 作者信息替换（优先级100）

### kilocode/config.json
定义了插件规则配置：
- **task_update_monitor**: 任务更新监控规则
- **global_document_control**: 全局文档控制规则（优先级110）
- **author_replacement**: 作者信息自动替换规则
- **document_structure**: 文档结构管理规则

### kilocode规则文件
实现了智能检测逻辑：
- **global_document_control_rule.py**: 路径验证和关键词检测
- **task_update_monitor_rule.py**: TODO列表更新监控
- **author_replacement_rule.py**: 作者信息自动替换
- **document_structure_rule.py**: 文档结构分析和管理

## 🚫 受限路径说明

以下路径不应存放过程控制文档和测试验证代码：

1. **docs/** - 仅用于公开的技术文档
2. **services/** - 仅用于业务服务代码
3. **lumoscribe/** - 仅用于核心应用代码
4. **monitoring/** - 仅用于监控配置
5. **pipelines/** - 仅用于CI/CD配置
6. **deployments/** - 仅用于部署配置

## ✅ 允许路径说明

以下路径专门用于存放过程控制和测试验证内容：

1. **docs/PROCESS_CONTROL/** - 过程控制文档
2. **docs/TEST_VERIFICATION/** - 测试验证文档  
3. **devops/process-control/** - 过程控制脚本和工具
4. **devops/test-verification/** - 测试验证工具和脚本

## 🎯 关键词检测

系统会自动检测以下关键词来识别过程控制和测试验证内容：

### 过程控制关键词
- todo, plan, schedule, milestone, progress
- status, report, control, process, verification

### 测试验证关键词  
- test, validate, quality, review, audit

## 🚀 kilocode插件规则效果

### 智能监控和提醒
1. **任务更新监控**: 自动检测TODO列表更新频率（优先级105）
2. **全局文档控制**: 阻止过程控制文档误放公开目录（优先级110）← 最高
3. **作者信息替换**: 自动将'kilo code'替换为'于海'（优先级100）
4. **文档结构管理**: 确保文档组织合理性和一致性（优先级90）

### 规则执行效果
- ✅ **实时检测**: 支持文件创建、修改时的实时规则检查
- ✅ **智能建议**: 提供正确的路径和格式建议
- ✅ **自动修复**: 支持部分问题的自动修复功能
- ✅ **警告提醒**: 通过警告信息提醒开发者注意规范

## 📊 现状确认

- ✅ **PROJECT_TODOS.md** 已移动到 docs/PROCESS_CONTROL/
- ✅ **全局规则配置** 已完成（config.json + mcp.json）
- ✅ **目录结构** 已建立并严格执行
- ✅ **智能检测逻辑** 已实现（4个规则文件）
- ✅ **kilocode插件系统** 已全面部署和配置

## 📋 新增全局规则：任务完成规范

### 🎯 规则说明
每完成一个任务或阶段，必须执行以下规范流程：

### 🔧 执行步骤
1. **任务标记** - 在 PROJECT_TODOS.md 中将任务状态更新为 "completed"
2. **文档更新** - 在相应文档中更新任务状态和完成时间
3. **代码提交** - 将相关代码变更提交到 Git 仓库
4. **质量检查** - 进行代码审查和质量检查
5. **知识沉淀** - 将任务经验和教训记录到文档中

### 📊 质量标准
- ✅ **完整性** - 确保所有相关文件都已更新
- ✅ **一致性** - 文档、代码、配置保持一致
- ✅ **可追溯性** - 记录任务完成的时间和负责人
- ✅ **可维护性** - 确保代码和文档易于理解和维护

### 🚀 执行要求
- 每个任务完成后必须立即执行此流程
- 项目经理负责监督执行情况
- 任务负责人负责具体执行

这套全局规则确保了项目管理的规范性和可追溯性，提高了团队协作效率。

这套全局规则确保了项目文档和代码的合理组织，避免了敏感信息的意外暴露。
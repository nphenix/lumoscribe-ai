# Phase 2: 模板驱动的数据模型设计

## 🎯 阶段目标

设计并实现一个AI增强的模板驱动数据模型，充分利用Phase 1的LangChain 1.0能力，为34个GJB438C军用软件标准模板的智能化处理和文档生成提供数据支撑。

**核心理念：**
- 在现有轻量级模板驱动架构基础上，安全集成AI能力
- 充分利用Phase 1的LangChain 1.0框架和多模型支持
- 建立CLI环境下的自动化AI幻觉防控机制
- 实现规则引擎与AI辅助的有机结合

## 📋 详细实施计划

### Day 1-2: 模板库和元数据管理 (2025.11.10-2025.11.11)

#### 2.1 模板库建设

**需要完成：**
- [ ] 设计多模板库架构，支持用户自定义模板集的目录化管理
- [ ] 实现模板目录自动扫描和存储库动态生成机制
- [ ] 建立模板集（TemplateSet）管理模型，每套模板一个目录
- [ ] 设计模板元数据模型（模板ID、类型、版本、描述等）
- [ ] 实现模板解析器，自动提取模板结构和占位符信息
- [ ] 建立模板分类和索引机制
- [ ] 集成LangChain 1.0进行AI辅助的模板分析和理解

**技术要点：**
- 支持多模板集的目录化管理（每套模板一个目录）
- 模板文件的自动发现和动态注册
- 模板集的独立管理和隔离
- 模板元数据的结构化存储
- 自动化的模板结构分析
- 模板版本控制和更新机制
- **AI增强功能：**
  - 利用LangChain 1.0进行模板内容理解
  - CLI环境下的自动化质量检查

#### 2.1.1 模板库存储策略设计

**架构选择：统一存储库 vs 分布式存储库**

经过评估，建议采用**统一存储库**架构：

**优势：**
- **数据一致性**：所有模板数据集中管理，便于维护数据一致性
- **跨模板关联**：支持不同模板集之间的关联分析和引用
- **统一管理**：简化备份、监控、权限控制等运维工作
- **资源共享**：规则库、占位符库等可以跨模板集共享
- **扩展性好**：新增模板集无需创建新的存储库

**实现方案：**
- 每套模板对应一个TemplateSet实体
- 模板文件物理存储在独立目录中
- 元数据统一存储在SQLite数据库中
- 通过template_set_id进行逻辑隔离

**TemplateSet模型：**
- `set_id`: 模板集ID（UUID）
- `set_name`: 模板集名称
- `description`: 模板集描述
- `directory_path`: 模板文件存储目录
- `created_at`: 创建时间
- `updated_at`: 更新时间

**模板文件管理：**
- 支持目录扫描自动发现新模板
- 支持模板文件的动态添加和删除
- 支持模板版本的自动识别和管理

#### 2.2 模板元数据模型设计

**需要完成：**
- [ ] 创建模板基本信息模型
- [ ] 设计模板分类和标签系统
- [ ] 实现模板版本管理
- [ ] 建立模板使用统计和分析

**数据类型：**
- 模板ID（UUID主键）
- 模板类型（GJB438C文档类型）
- 模板版本（语义化版本号）
- 模板描述（文本信息）
- 占位符列表（JSON格式）

### Day 3-4: 占位符识别和规则库设计 (2025.11.12-2025.11.13)

#### 2.3 占位符识别系统

**需要完成：**
- [ ] 设计占位符识别算法，自动检测模板中的可填充字段
- [ ] 建立占位符元数据模型（字段名、类型、约束、默认值等）
- [ ] 实现占位符分类和优先级管理
- [ ] 设计占位符验证规则

**占位符类型：**
- 基本字段（文本、数字、日期）
- 选择字段（枚举值、下拉选项）
- 复杂字段（表格、列表、嵌套结构）
- 计算字段（基于规则的动态计算）

#### 2.4 规则库设计

**需要完成：**
- [ ] 设计规则库结构，支持模板填充规则的存储和管理
- [ ] 实现规则匹配和执行引擎
- [ ] 建立规则优先级和冲突解决机制
- [ ] 设计规则版本控制和审计

**规则类型：**
- 填充规则（字段值计算）
- 验证规则（数据格式验证）
- 依赖规则（字段间依赖关系）
- 业务规则（行业特定规则）

### Day 5: 内容填充引擎和文档生成 (2025.11.14)

#### 2.5 内容填充引擎设计

**需要完成：**
- [ ] 设计内容填充引擎的数据模型
- [ ] 实现模板与规则的映射关系管理
- [ ] 建立填充历史和版本控制机制
- [ ] 设计错误处理和验证机制

**核心功能：**
- 模板与数据的自动匹配
- 规则引擎的集成
- 填充结果的验证和校验
- 填充历史的记录和追踪

#### 2.6 文档生成和输出管理

**需要完成：**
- [ ] 设计输出文档的数据模型和存储结构
- [ ] 实现文档生成配置和模板绑定机制
- [ ] 建立生成日志和审计追踪
- [ ] 设计导出格式和版本管理

**输出格式：**
- Word文档（.docx）
- PDF文档
- HTML文档
- Markdown文档

## 🚀 实施里程碑

| 日期 | 完成内容 | 验收标准 |
|------|----------|----------|
| 2025.11.11 | 模板库建设 | 多模板集目录管理✅ |
| 2025.11.13 | 占位符识别和规则库 | 自动识别占位符✅ |
| 2025.11.14 | 内容填充和文档生成 | 自动生成文档✅ |

## 📊 技术规范

### 模板驱动架构设计原则

1. **轻量级设计**
   - 避免过度复杂的数据库架构
   - 专注于模板处理和文档生成
   - 简化系统组件和依赖

2. **高性能处理**
   - 快速的模板解析和占位符识别
   - 高效的规则匹配和执行
   - 快速的文档生成和导出

3. **可扩展性**
   - 支持新模板的快速接入
   - 规则库的动态扩展
   - 输出格式的灵活配置

### 核心数据模型

```mermaid
graph TB
    subgraph TemplateRepository[模板存储库]
        TL[TemplateLibrary 模板库]
        TS[TemplateSet 模板集]
        TM[TemplateMeta 模板元数据]
        PH[Placeholder 占位符]
        RL[RuleLibrary 规则库]
        AI[AIPromptTemplate AI提示词模板]
        AR[AIRecommendation AI推荐]
    end
    
    subgraph AIIntegration[AI集成层]
        LC[LangChain 1.0]
        MM[MultiModel 多模型路由]
        CV[ConsensusValidation 共识验证]
    end
    
    subgraph ContentEngine[内容填充引擎]
        CE[ContentEngine 内容引擎]
        FH[FillHistory 填充历史]
        VR[ValidationResult 验证结果]
    end
    
    subgraph DocumentGenerator[文档生成器]
        DG[DocumentGenerator 生成器]
        DO[DocumentOutput 输出文档]
        LG[Log 日志]
    end
    
    TL --> TS
    TS --> TM
    TM --> PH
    TM --> RL
    TM --> AI
    PH --> CE
    RL --> CE
    AI --> AR
    LC --> MM
    MM --> CV
    CV --> AR
    AR --> CE
    CE --> FH
    CE --> VR
    VR --> DG
    DG --> DO
    DG --> LG
```

#### 模板元数据模型

```mermaid
erDiagram
    TemplateLibrary ||--o{ TemplateSet : contains
    TemplateSet ||--o{ TemplateMeta : manages
    TemplateMeta ||--o{ Placeholder : contains
    TemplateMeta ||--o{ RuleLibrary : has
    
    TemplateLibrary {
        string library_id PK
        string library_name
        string description
        timestamp created_at
    }
    
    TemplateSet {
        string set_id PK
        string library_id FK
        string set_name
        string directory_path
        string description
        timestamp created_at
    }
    
    TemplateMeta {
        string template_id PK
        string set_id FK
        string template_name
        string template_type
        string version
        string description
        json template_structure
        json ai_prompt_templates
        timestamp created_at
        timestamp updated_at
    }
    
    Placeholder {
        string placeholder_id PK
        string template_id FK
        string field_name
        string field_type
        string constraints
        string default_value
        string validation_rules
        timestamp created_at
    }
    
    RuleLibrary {
        string rule_id PK
        string template_id FK
        string rule_type
        string rule_expression
        string priority
        string description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    
    AIRecommendation {
        string recommendation_id PK
        string template_id FK
        string placeholder_id FK
        string recommendation_text
        string confidence_score
        string model_source
        timestamp generated_at
        boolean is_applied
    }
```

#### 内容填充引擎模型

```mermaid
erDiagram
    ContentEngine ||--o{ FillHistory : generates
    ContentEngine ||--o{ ValidationResult : produces
    
    ContentEngine {
        string engine_id PK
        string template_id FK
        json input_data
        string status
        timestamp created_at
    }
    
    FillHistory {
        string history_id PK
        string engine_id FK
        json output_data
        timestamp filled_at
        string version
    }
    
    ValidationResult {
        string result_id PK
        string engine_id FK
        boolean is_valid
        json validation_errors
        timestamp validated_at
    }
```

#### AI增强字段规范

**TemplateLibrary 模板库存储模型：**
- `library_id`: 模板库ID（UUID主键）
- `library_name`: 模板库名称
- `description`: 模板库描述
- `created_at`: 创建时间
- `ai_enabled`: 是否启用AI功能（默认false）

**TemplateSet 模板集模型：**
- `set_id`: 模板集ID（UUID主键）
- `library_id`: 所属模板库ID
- `set_name`: 模板集名称
- `directory_path`: 模板文件存储目录
- `description`: 模板集描述
- `created_at`: 创建时间
- `ai_assist_enabled`: AI辅助是否启用

**TemplateMeta 模板元数据模型：**
- `template_id`: 模板唯一标识符（UUID主键）
- `set_id`: 所属模板集ID
- `template_name`: 模板名称
- `template_type`: 模板类型（GJB438C文档类型）
- `version`: 模板版本号（语义化版本）
- `description`: 模板描述
- `template_structure`: 模板结构（JSON格式）
- `ai_prompt_templates`: AI提示词模板（JSON数组）
- `ai_suggestions`: AI建议配置（JSON）
- `created_at`: 创建时间
- `updated_at`: 更新时间
- `ai_last_trained`: AI模型最后训练时间

**Placeholder 占位符模型：**
- `placeholder_id`: 占位符ID（UUID主键）
- `template_id`: 所属模板ID
- `field_name`: 字段名称（唯一标识）
- `field_type`: 字段类型（text, number, date, enum, table, calculated）
- `constraints`: 约束条件（JSON格式）
- `default_value`: 默认值
- `validation_rules`: 验证规则（JSON格式）
- `ai_suggestion_enabled`: 是否启用AI建议
- `ai_context`: AI上下文信息（JSON）
- `created_at`: 创建时间
- `last_modified`: 最后修改时间

**RuleLibrary 规则库模型：**
- `rule_id`: 规则ID（UUID主键）
- `template_id`: 所属模板ID
- `rule_type`: 规则类型（filling, validation, dependency, business）
- `rule_expression`: 规则表达式（支持表达式语言）
- `priority`: 优先级（1-10，数字越大优先级越高）
- `description`: 规则描述
- `is_active`: 规则是否激活
- `created_at`: 创建时间
- `updated_at`: 更新时间
- `ai_generated`: 是否由AI生成

**AIRecommendation AI推荐模型：**
- `recommendation_id`: 推荐ID（UUID主键）
- `template_id`: 所属模板ID
- `placeholder_id`: 相关占位符ID
- `recommendation_text`: 推荐内容
- `confidence_score`: 置信度分数（0.0-1.0）
- `model_source`: 模型来源（model1, model2, consensus）
- `generated_at`: 生成时间
- `is_applied`: 是否已应用
- `applied_at`: 应用时间
- `feedback_score`: 用户反馈评分（1-5星）
- `context_data`: 生成时的上下文数据（JSON）

#### MVP核心字段规范

**TemplateLibrary 模板库存储模型：**
- `library_id`: 模板库ID（UUID主键）
- `library_name`: 模板库名称
- `description`: 模板库描述
- `created_at`: 创建时间

**TemplateSet 模板集模型：**
- `set_id`: 模板集ID（UUID主键）
- `library_id`: 所属模板库ID
- `set_name`: 模板集名称
- `directory_path`: 模板文件存储目录
- `description`: 模板集描述
- `created_at`: 创建时间

**TemplateMeta 模板元数据模型：**
- `template_id`: 模板唯一标识符
- `set_id`: 所属模板集ID
- `template_name`: 模板名称
- `template_type`: 模板类型（GJB438C文档类型）
- `version`: 模板版本号
- `description`: 模板描述
- `template_structure`: 模板结构（JSON）

**Placeholder 占位符模型：**
- `placeholder_id`: 占位符ID
- `template_id`: 所属模板ID
- `field_name`: 字段名称
- `field_type`: 字段类型
- `constraints`: 约束条件
- `default_value`: 默认值

**RuleLibrary 规则库模型：**
- `rule_id`: 规则ID
- `template_id`: 所属模板ID
- `rule_type`: 规则类型
- `rule_expression`: 规则表达式
- `priority`: 优先级
- `description`: 规则描述

## ⚠️ 技术挑战和解决方案

### 实施挑战

1. **模板解析复杂性**
   - GJB438C模板结构复杂
   - 占位符格式多样
   - 嵌套结构处理

2. **规则引擎设计**
   - 规则表达式的灵活性
   - 规则优先级管理
   - 规则冲突解决

3. **性能优化**
   - 大文档处理性能
   - 规则匹配效率
   - 文档生成速度

### 解决方案

1. **模板解析优化**
   - 采用分层解析策略
   - 建立模板模式库
   - 实现缓存机制

2. **规则引擎实现**
   - 使用轻量级规则引擎
   - 建立规则优先级算法
   - 实现规则测试框架

3. **性能优化措施**
    - 异步处理机制
    - 批量处理支持
    - 内存优化策略
    - 缓存策略（模板缓存、规则缓存、AI结果缓存）

### 错误处理和容错机制
1. **模板解析错误处理**
   - 模板格式验证
   - 占位符识别失败处理
   - 嵌套结构解析异常处理

2. **规则执行错误处理**
   - 规则表达式语法错误
   - 规则冲突检测和解决
   - 规则执行超时处理

3. **AI集成错误处理**
   - 模型调用失败处理
   - AI建议质量验证
   - 多模型共识验证失败

4. **容错机制**
   - 降级策略（AI功能不可用时的处理）
   - 数据回滚机制
   - 操作日志和审计追踪

### 安全性和权限控制
1. **数据安全**
   - 模板文件访问控制
   - 敏感信息加密存储
   - 数据传输安全

2. **AI安全**
   - AI幻觉防控机制
   - 输出内容审核
   - 模型调用权限控制

3. **操作安全**
   - 用户操作审计
   - 权限分级管理
   - 操作日志记录

## 🎯 下一步计划

完成模板驱动数据模型设计后，进入Phase 3：API基础设施搭建，为模板处理和文档生成提供统一的API服务。

## 📝 备注

模板驱动架构的优势：
1. **业务聚焦**：专注于模板处理和文档生成
2. **轻量高效**：避免复杂的混合数据库架构
3. **易于维护**：简化系统组件和依赖关系
4. **快速迭代**：支持快速的功能迭代和优化

需要关注的重点：
1. **模板兼容性**：确保对34个GJB438C模板的全面支持
2. **规则灵活性**：支持复杂业务规则的定义和执行
3. **性能保障**：保证大文档处理的性能和响应速度
4. **扩展性**：为未来新模板和新功能预留扩展空间
5. **AI安全性**：建立完善的AI幻觉防控和质量保证机制
6. **数据一致性**：确保模板数据的完整性和一致性
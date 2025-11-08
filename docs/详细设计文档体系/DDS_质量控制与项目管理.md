# 质量控制与项目管理设计文档

## 修订记录

| 版本 | 日期 | 作者 | 描述 |
|------|------|------|------|
| 1.0 | 2025-10-29 | 于海 | 初始版本 |

---

## 5. 项目信息管理

### 5.1 项目信息管理架构

```mermaid
graph TB
    subgraph 项目信息输入层
        A[项目基本信息]
        B[技术栈信息]
        C[团队信息]
        D[需求信息]
        E[约束条件]
    end
    
    subgraph 信息验证层
        F[格式验证器]
        G[完整性检查器]
        H[一致性验证器]
        I[合规性检查器]
    end
    
    subgraph 信息处理层
        J[信息标准化器]
        K[上下文构建器]
        L[知识关联器]
        M[模板匹配器]
    end
    
    subgraph 信息存储层
        N[项目信息数据库]
        O[上下文缓存]
        P[关联关系存储]
    end
    
    subgraph 应用接口层
        Q[信息查询接口]
        R[上下文获取接口]
        S[关联分析接口]
    end
    
    A --> F
    B --> F
    C --> F
    D --> F
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    J --> N
    K --> O
    L --> P
    N --> Q
    O --> R
    P --> S
```

### 5.2 项目信息模型

#### 5.2.1 项目基本信息模型

```python
class ProjectBasicInfo:
    def __init__(self):
        self.project_id = None
        self.project_name = None
        self.project_type = None
        self.project_description = None
        self.start_date = None
        self.end_date = None
        self.project_status = None
        self.priority = None
        self.budget = None
        self.client_info = None
    
    def validate(self):
        """
        验证项目基本信息
        """
        errors = []
        
        # 必填字段验证
        required_fields = ['project_name', 'project_type', 'project_description']
        for field in required_fields:
            if not getattr(self, field):
                errors.append(f"{field} 是必填字段")
        
        # 格式验证
        if self.project_name and len(self.project_name) > 100:
            errors.append("项目名称长度不能超过100个字符")
        
        if self.project_type and self.project_type not in self.get_valid_project_types():
            errors.append(f"无效的项目类型: {self.project_type}")
        
        if self.start_date and self.end_date:
            if self.start_date >= self.end_date:
                errors.append("开始日期必须早于结束日期")
        
        if self.budget and self.budget <= 0:
            errors.append("预算必须大于0")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def get_valid_project_types(self):
        """
        获取有效的项目类型
        """
        return [
            '软件开发', '系统集成', '咨询服务', '产品研发',
            '政府项目', '企业应用', '移动应用', 'Web应用',
            '数据分析', '人工智能', '物联网', '区块链'
        ]
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'project_id': self.project_id,
            'project_name': self.project_name,
            'project_type': self.project_type,
            'project_description': self.project_description,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'project_status': self.project_status,
            'priority': self.priority,
            'budget': self.budget,
            'client_info': self.client_info
        }
    
    @classmethod
    def from_dict(cls, data):
        """
        从字典创建对象
        """
        instance = cls()
        for key, value in data.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        return instance
```

#### 5.2.2 技术栈信息模型

```python
class TechStackInfo:
    def __init__(self):
        self.frontend_tech = []
        self.backend_tech = []
        self.database_tech = []
        self.devops_tech = []
        self.testing_tech = []
        self.deployment_env = []
        self.third_party_libs = []
        self.architecture_pattern = None
        self.communication_protocols = []
    
    def validate(self):
        """
        验证技术栈信息
        """
        errors = []
        
        # 技术栈完整性检查
        if not self.frontend_tech and not self.backend_tech:
            errors.append("至少需要指定前端或后端技术")
        
        # 技术栈兼容性检查
        if not self.check_tech_compatibility():
            errors.append("技术栈存在兼容性问题")
        
        # 部署环境检查
        if not self.deployment_env:
            errors.append("必须指定至少一个部署环境")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def check_tech_compatibility(self):
        """
        检查技术栈兼容性
        """
        # 定义技术兼容性规则
        compatibility_rules = {
            # 前端-后端兼容性
            ('React', 'Node.js'): True,
            ('React', 'Python'): True,
            ('React', 'Java'): True,
            ('Vue.js', 'Node.js'): True,
            ('Vue.js', 'Python'): True,
            ('Vue.js', 'Java'): True,
            ('Angular', 'Node.js'): True,
            ('Angular', 'Java'): True,
            ('Angular', 'Python'): True,
            
            # 数据库兼容性
            ('Node.js', 'MongoDB'): True,
            ('Node.js', 'PostgreSQL'): True,
            ('Python', 'PostgreSQL'): True,
            ('Python', 'MySQL'): True,
            ('Java', 'Oracle'): True,
            ('Java', 'MySQL'): True,
            
            # 部署环境兼容性
            ('Docker', 'Kubernetes'): True,
            ('Docker', 'Docker Swarm'): True,
            ('Kubernetes', 'AWS'): True,
            ('Kubernetes', 'Azure'): True,
            ('Kubernetes', 'GCP'): True,
        }
        
        # 检查前端-后端兼容性
        for frontend in self.frontend_tech:
            for backend in self.backend_tech:
                if (frontend, backend) not in compatibility_rules:
                    return False
        
        # 检查后端-数据库兼容性
        for backend in self.backend_tech:
            for database in self.database_tech:
                if (backend, database) not in compatibility_rules:
                    return False
        
        # 检查部署环境兼容性
        for i, env1 in enumerate(self.deployment_env):
            for env2 in self.deployment_env[i+1:]:
                if (env1, env2) not in compatibility_rules:
                    return False
        
        return True
    
    def get_tech_recommendations(self):
        """
        获取技术推荐
        """
        recommendations = []
        
        # 基于现有技术栈推荐
        if 'React' in self.frontend_tech and 'Node.js' not in self.backend_tech:
            recommendations.append({
                'type': 'backend',
                'tech': 'Node.js',
                'reason': '与React前端配合良好，技术栈统一'
            })
        
        if 'Python' in self.backend_tech and 'Django' not in self.third_party_libs:
            recommendations.append({
                'type': 'framework',
                'tech': 'Django',
                'reason': 'Python生态中最成熟的Web框架'
            })
        
        if 'PostgreSQL' in self.database_tech and 'Redis' not in self.database_tech:
            recommendations.append({
                'type': 'database',
                'tech': 'Redis',
                'reason': '作为缓存层，提升系统性能'
            })
        
        if 'Docker' in self.devops_tech and 'Kubernetes' not in self.devops_tech:
            recommendations.append({
                'type': 'devops',
                'tech': 'Kubernetes',
                'reason': '容器编排，提升部署和管理效率'
            })
        
        return recommendations
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'frontend_tech': self.frontend_tech,
            'backend_tech': self.backend_tech,
            'database_tech': self.database_tech,
            'devops_tech': self.devops_tech,
            'testing_tech': self.testing_tech,
            'deployment_env': self.deployment_env,
            'third_party_libs': self.third_party_libs,
            'architecture_pattern': self.architecture_pattern,
            'communication_protocols': self.communication_protocols
        }
```

#### 5.2.3 团队信息模型

```python
class TeamInfo:
    def __init__(self):
        self.team_id = None
        self.team_name = None
        self.team_size = None
        self.team_members = []
        self.roles_distribution = {}
        self.skill_matrix = {}
        self.experience_level = None
        self.working_model = None  # 远程、现场、混合
        self.time_zone = None
        self.communication_tools = []
    
    def validate(self):
        """
        验证团队信息
        """
        errors = []
        
        # 必填字段验证
        if not self.team_name:
            errors.append("团队名称是必填字段")
        
        if not self.team_members:
            errors.append("团队成员不能为空")
        
        # 团队规模验证
        if self.team_size and self.team_size <= 0:
            errors.append("团队规模必须大于0")
        
        if self.team_size and len(self.team_members) != self.team_size:
            errors.append("团队成员数量与团队规模不匹配")
        
        # 角色分布验证
        if not self.roles_distribution:
            errors.append("必须指定角色分布")
        
        # 工作模式验证
        valid_working_models = ['远程', '现场', '混合']
        if self.working_model and self.working_model not in valid_working_models:
            errors.append(f"无效的工作模式: {self.working_model}")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors
        }
    
    def calculate_team_capacity(self):
        """
        计算团队产能
        """
        # 基础产能计算
        base_capacity = {
            'developer': 1.0,
            'designer': 0.8,
            'tester': 0.9,
            'manager': 0.7,
            'architect': 0.8
        }
        
        total_capacity = 0
        for role, count in self.roles_distribution.items():
            role_capacity = base_capacity.get(role, 0.5)
            total_capacity += role_capacity * count
        
        # 根据经验水平调整
        experience_multiplier = {
            '初级': 0.7,
            '中级': 1.0,
            '高级': 1.3,
            '专家': 1.5
        }
        
        if self.experience_level:
            multiplier = experience_multiplier.get(self.experience_level, 1.0)
            total_capacity *= multiplier
        
        # 根据工作模式调整
        working_model_multiplier = {
            '现场': 1.0,
            '混合': 0.9,
            '远程': 0.85
        }
        
        if self.working_model:
            multiplier = working_model_multiplier.get(self.working_model, 1.0)
            total_capacity *= multiplier
        
        return {
            'total_capacity': total_capacity,
            'effective_team_size': int(total_capacity),
            'capacity_details': {
                'base_capacity': total_capacity,
                'experience_adjustment': experience_multiplier.get(self.experience_level, 1.0),
                'working_model_adjustment': working_model_multiplier.get(self.working_model, 1.0)
            }
        }
    
    def get_skill_gaps(self, required_skills):
        """
        获取技能缺口
        """
        skill_gaps = []
        
        for skill, required_level in required_skills.items():
            current_level = self.skill_matrix.get(skill, 0)
            if current_level < required_level:
                skill_gaps.append({
                    'skill': skill,
                    'current_level': current_level,
                    'required_level': required_level,
                    'gap': required_level - current_level,
                    'priority': 'high' if required_level - current_level > 2 else 'medium'
                })
        
        return skill_gaps
    
    def to_dict(self):
        """
        转换为字典
        """
        return {
            'team_id': self.team_id,
            'team_name': self.team_name,
            'team_size': self.team_size,
            'team_members': self.team_members,
            'roles_distribution': self.roles_distribution,
            'skill_matrix': self.skill_matrix,
            'experience_level': self.experience_level,
            'working_model': self.working_model,
            'time_zone': self.time_zone,
            'communication_tools': self.communication_tools
        }
```

### 5.3 项目信息验证与处理

#### 5.3.1 信息验证器

```python
class ProjectInfoValidator:
    def __init__(self):
        self.validation_rules = self.load_validation_rules()
        self.compliance_checker = ComplianceChecker()
    
    def load_validation_rules(self):
        """
        加载验证规则
        """
        return {
            'project_name': {
                'required': True,
                'max_length': 100,
                'pattern': r'^[a-zA-Z0-9\u4e00-\u9fa5\s\-_]+$',
                'error_message': '项目名称只能包含字母、数字、中文、空格、连字符和下划线'
            },
            'project_type': {
                'required': True,
                'allowed_values': [
                    '软件开发', '系统集成', '咨询服务', '产品研发',
                    '政府项目', '企业应用', '移动应用', 'Web应用',
                    '数据分析', '人工智能', '物联网', '区块链'
                ],
                'error_message': '无效的项目类型'
            },
            'budget': {
                'required': False,
                'min_value': 0,
                'max_value': 100000000,
                'error_message': '预算必须在0到100,000,000之间'
            },
            'team_size': {
                'required': True,
                'min_value': 1,
                'max_value': 100,
                'error_message': '团队规模必须在1到100之间'
            }
        }
    
    def validate_project_info(self, project_info):
        """
        验证项目信息
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }
        
        # 1. 基础字段验证
        field_errors = self.validate_fields(project_info)
        validation_result['errors'].extend(field_errors)
        
        # 2. 业务逻辑验证
        business_errors = self.validate_business_logic(project_info)
        validation_result['errors'].extend(business_errors)
        
        # 3. 合规性检查
        compliance_result = self.compliance_checker.check_compliance(project_info)
        validation_result['errors'].extend(compliance_result['errors'])
        validation_result['warnings'].extend(compliance_result['warnings'])
        
        # 4. 生成建议
        suggestions = self.generate_suggestions(project_info)
        validation_result['suggestions'].extend(suggestions)
        
        # 5. 更新验证结果
        validation_result['is_valid'] = len(validation_result['errors']) == 0
        
        return validation_result
    
    def validate_fields(self, project_info):
        """
        验证字段
        """
        errors = []
        
        for field_name, field_value in project_info.items():
            if field_name in self.validation_rules:
                rule = self.validation_rules[field_name]
                field_errors = self.apply_validation_rule(field_name, field_value, rule)
                errors.extend(field_errors)
        
        return errors
    
    def apply_validation_rule(self, field_name, field_value, rule):
        """
        应用验证规则
        """
        errors = []
        
        # 必填验证
        if rule.get('required', False) and not field_value:
            errors.append(f"{field_name} 是必填字段")
            return errors
        
        # 如果字段为空且不是必填，跳过其他验证
        if not field_value:
            return errors
        
        # 长度验证
        if 'max_length' in rule and len(str(field_value)) > rule['max_length']:
            errors.append(f"{field_name} 长度不能超过 {rule['max_length']} 个字符")
        
        # 数值范围验证
        if isinstance(field_value, (int, float)):
            if 'min_value' in rule and field_value < rule['min_value']:
                errors.append(f"{field_name} 不能小于 {rule['min_value']}")
            if 'max_value' in rule and field_value > rule['max_value']:
                errors.append(f"{field_name} 不能大于 {rule['max_value']}")
        
        # 模式验证
        if 'pattern' in rule:
            import re
            if not re.match(rule['pattern'], str(field_value)):
                errors.append(rule.get('error_message', f"{field_name} 格式不正确"))
        
        # 允许值验证
        if 'allowed_values' in rule and field_value not in rule['allowed_values']:
            errors.append(f"{field_name} 必须是以下值之一: {', '.join(rule['allowed_values'])}")
        
        return errors
    
    def validate_business_logic(self, project_info):
        """
        验证业务逻辑
        """
        errors = []
        
        # 项目时间逻辑验证
        start_date = project_info.get('start_date')
        end_date = project_info.get('end_date')
        
        if start_date and end_date:
            if start_date >= end_date:
                errors.append("项目开始日期必须早于结束日期")
            
            # 检查项目持续时间是否合理
            duration = (end_date - start_date).days
            if duration > 365 * 2:  # 超过2年
                errors.append("项目持续时间过长，建议分阶段实施")
            elif duration < 7:  # 少于1周
                errors.append("项目持续时间过短，可能无法完成有效工作")
        
        # 预算与团队规模匹配验证
        budget = project_info.get('budget')
        team_size = project_info.get('team_size')
        
        if budget and team_size:
            budget_per_person = budget / team_size
            if budget_per_person < 10000:  # 每人预算少于1万
                errors.append("预算可能不足以支持团队规模")
        
        # 技术栈与项目类型匹配验证
        project_type = project_info.get('project_type')
        tech_stack = project_info.get('tech_stack', {})
        
        if project_type and tech_stack:
            compatibility_issues = self.check_tech_stack_compatibility(project_type, tech_stack)
            errors.extend(compatibility_issues)
        
        return errors
    
    def check_tech_stack_compatibility(self, project_type, tech_stack):
        """
        检查技术栈与项目类型的兼容性
        """
        issues = []
        
        # 定义项目类型与技术栈的兼容性规则
        compatibility_rules = {
            '移动应用': {
                'required_frontend': ['React Native', 'Flutter', 'Swift', 'Kotlin'],
                'recommended_backend': ['Node.js', 'Python', 'Java'],
                'warning_if_missing': '移动应用项目应指定移动开发技术'
            },
            'Web应用': {
                'required_frontend': ['React', 'Vue.js', 'Angular'],
                'recommended_backend': ['Node.js', 'Python', 'Java', 'PHP'],
                'warning_if_missing': 'Web应用项目应指定前端框架'
            },
            '数据分析': {
                'required_backend': ['Python', 'R'],
                'recommended_database': ['PostgreSQL', 'MongoDB', 'ClickHouse'],
                'warning_if_missing': '数据分析项目应指定数据处理技术'
            },
            '人工智能': {
                'required_backend': ['Python'],
                'recommended_libs': ['TensorFlow', 'PyTorch', 'Scikit-learn'],
                'warning_if_missing': 'AI项目应指定机器学习框架'
            }
        }
        
        if project_type in compatibility_rules:
            rule = compatibility_rules[project_type]
            
            # 检查必需技术
            if 'required_frontend' in rule:
                frontend_tech = tech_stack.get('frontend_tech', [])
                if not any(tech in frontend_tech for tech in rule['required_frontend']):
                    issues.append(rule['warning_if_missing'])
            
            if 'required_backend' in rule:
                backend_tech = tech_stack.get('backend_tech', [])
                if not any(tech in backend_tech for tech in rule['required_backend']):
                    issues.append(rule['warning_if_missing'])
        
        return issues
    
    def generate_suggestions(self, project_info):
        """
        生成建议
        """
        suggestions = []
        
        # 项目规模建议
        team_size = project_info.get('team_size')
        if team_size:
            if team_size > 20:
                suggestions.append({
                    'type': 'team_structure',
                    'message': '大型团队建议采用敏捷开发方法，分小组管理'
                })
            elif team_size < 3:
                suggestions.append({
                    'type': 'team_structure',
                    'message': '小型团队建议采用全栈开发模式，提高效率'
                })
        
        # 技术栈建议
        tech_stack = project_info.get('tech_stack', {})
        if not tech_stack.get('devops_tech'):
            suggestions.append({
                'type': 'technology',
                'message': '建议添加DevOps技术，如Docker、CI/CD工具'
            })
        
        if not tech_stack.get('testing_tech'):
            suggestions.append({
                'type': 'technology',
                'message': '建议指定测试框架和工具，确保代码质量'
            })
        
        # 项目管理建议
        project_type = project_info.get('project_type')
        if project_type in ['政府项目', '大型企业应用']:
            suggestions.append({
                'type': 'project_management',
                'message': '建议采用瀑布模型或混合模型，确保文档完整性'
            })
        elif project_type in ['移动应用', 'Web应用']:
            suggestions.append({
                'type': 'project_management',
                'message': '建议采用敏捷开发方法，快速迭代'
            })
        
        return suggestions
```

#### 5.3.2 上下文构建器

```python
class ContextBuilder:
    def __init__(self):
        self.knowledge_retriever = KnowledgeRetriever()
        self.template_matcher = TemplateMatcher()
        self.context_enricher = ContextEnricher()
    
    def build_context(self, project_info, knowledge_results=None, template_info=None):
        """
        构建项目上下文
        """
        context = {
            'project_context': self.build_project_context(project_info),
            'technical_context': self.build_technical_context(project_info),
            'team_context': self.build_team_context(project_info),
            'domain_context': self.build_domain_context(project_info),
            'knowledge_context': self.build_knowledge_context(knowledge_results),
            'template_context': self.build_template_context(template_info)
        }
        
        # 丰富上下文
        enriched_context = self.context_enricher.enrich(context, project_info)
        
        return enriched_context
    
    def build_project_context(self, project_info):
        """
        构建项目上下文
        """
        basic_info = project_info.get('basic_info', {})
        
        project_context = {
            'project_name': basic_info.get('project_name'),
            'project_type': basic_info.get('project_type'),
            'project_description': basic_info.get('project_description'),
            'project_scale': self.determine_project_scale(project_info),
            'project_complexity': self.assess_project_complexity(project_info),
            'project_phase': basic_info.get('project_status', '规划阶段'),
            'key_objectives': self.extract_key_objectives(basic_info.get('project_description', '')),
            'success_criteria': self.define_success_criteria(project_info),
            'risk_factors': self.identify_risk_factors(project_info)
        }
        
        return project_context
    
    def determine_project_scale(self, project_info):
        """
        确定项目规模
        """
        team_size = project_info.get('team_info', {}).get('team_size', 0)
        budget = project_info.get('basic_info', {}).get('budget', 0)
        duration = self.calculate_project_duration(project_info)
        
        # 综合评估项目规模
        scale_score = 0
        
        # 团队规模评分
        if team_size <= 5:
            scale_score += 1
        elif team_size <= 15:
            scale_score += 2
        elif team_size <= 30:
            scale_score += 3
        else:
            scale_score += 4
        
        # 预算评分
        if budget <= 100000:
            scale_score += 1
        elif budget <= 500000:
            scale_score += 2
        elif budget <= 2000000:
            scale_score += 3
        else:
            scale_score += 4
        
        # 持续时间评分
        if duration <= 30:  # 1个月
            scale_score += 1
        elif duration <= 90:  # 3个月
            scale_score += 2
        elif duration <= 180:  # 6个月
            scale_score += 3
        else:
            scale_score += 4
        
        # 确定规模等级
        avg_score = scale_score / 3
        if avg_score <= 1.5:
            return '小型'
        elif avg_score <= 2.5:
            return '中型'
        elif avg_score <= 3.5:
            return '大型'
        else:
            return '超大型'
    
    def assess_project_complexity(self, project_info):
        """
        评估项目复杂度
        """
        complexity_factors = {
            'tech_stack_diversity': 0,
            'integration_complexity': 0,
            'domain_complexity': 0,
            'team_distribution': 0,
            'requirement_volatility': 0
        }
        
        # 技术栈多样性
        tech_stack = project_info.get('tech_stack', {})
        tech_count = (
            len(tech_stack.get('frontend_tech', [])) +
            len(tech_stack.get('backend_tech', [])) +
            len(tech_stack.get('database_tech', [])) +
            len(tech_stack.get('devops_tech', []))
        )
        
        if tech_count <= 3:
            complexity_factors['tech_stack_diversity'] = 1
        elif tech_count <= 6:
            complexity_factors['tech_stack_diversity'] = 2
        elif tech_count <= 10:
            complexity_factors['tech_stack_diversity'] = 3
        else:
            complexity_factors['tech_stack_diversity'] = 4
        
        # 集成复杂度
        project_type = project_info.get('basic_info', {}).get('project_type', '')
        if project_type in ['系统集成', '企业应用']:
            complexity_factors['integration_complexity'] = 4
        elif project_type in ['Web应用', '移动应用']:
            complexity_factors['integration_complexity'] = 3
        elif project_type in ['产品研发', '数据分析']:
            complexity_factors['integration_complexity'] = 2
        else:
            complexity_factors['integration_complexity'] = 1
        
        # 领域复杂度
        if project_type in ['人工智能', '区块链', '物联网']:
            complexity_factors['domain_complexity'] = 4
        elif project_type in ['数据分析', '政府项目']:
            complexity_factors['domain_complexity'] = 3
        elif project_type in ['软件开发', '系统集成']:
            complexity_factors['domain_complexity'] = 2
        else:
            complexity_factors['domain_complexity'] = 1
        
        # 团队分布
        working_model = project_info.get('team_info', {}).get('working_model', '')
        if working_model == '远程':
            complexity_factors['team_distribution'] = 3
        elif working_model == '混合':
            complexity_factors['team_distribution'] = 2
        else:
            complexity_factors['team_distribution'] = 1
        
        # 计算总体复杂度
        total_complexity = sum(complexity_factors.values()) / len(complexity_factors)
        
        if total_complexity <= 1.5:
            return '低'
        elif total_complexity <= 2.5:
            return '中'
        elif total_complexity <= 3.5:
            return '高'
        else:
            return '极高'
    
    def calculate_project_duration(self, project_info):
        """
        计算项目持续时间
        """
        start_date = project_info.get('basic_info', {}).get('start_date')
        end_date = project_info.get('basic_info', {}).get('end_date')
        
        if start_date and end_date:
            return (end_date - start_date).days
        else:
            return 0
    
    def extract_key_objectives(self, project_description):
        """
        从项目描述中提取关键目标
        """
        # 简单的关键词提取
        objective_keywords = [
            '实现', '开发', '构建', '创建', '设计', '部署',
            '优化', '改进', '提升', '降低', '减少', '增加'
        ]
        
        objectives = []
        sentences = project_description.split('。')
        
        for sentence in sentences:
            for keyword in objective_keywords:
                if keyword in sentence:
                    objectives.append(sentence.strip())
                    break
        
        return objectives[:5]  # 最多返回5个目标
    
    def define_success_criteria(self, project_info):
        """
        定义成功标准
        """
        project_type = project_info.get('basic_info', {}).get('project_type', '')
        
        success_criteria = {
            '软件开发': [
                '功能完整性',
                '代码质量',
                '系统稳定性',
                '用户体验',
                '交付时间'
            ],
            '系统集成': [
                '系统兼容性',
                '数据一致性',
                '性能指标',
                '安全性',
                '可维护性'
            ],
            '移动应用': [
                '用户活跃度',
                '应用稳定性',
                '响应速度',
                '用户评分',
                '市场占有率'
            ],
            '数据分析': [
                '数据准确性',
                '分析效率',
                '洞察价值',
                '可视化效果',
                '决策支持'
            ]
        }
        
        return success_criteria.get(project_type, [
            '项目目标达成',
            '质量标准满足',
            '时间成本控制',
            '客户满意度',
            '团队成长'
        ])
    
    def identify_risk_factors(self, project_info):
        """
        识别风险因素
        """
        risk_factors = []
        
        # 技术风险
        tech_stack = project_info.get('tech_stack', {})
        if len(tech_stack.get('frontend_tech', [])) > 2:
            risk_factors.append({
                'type': '技术风险',
                'description': '前端技术栈过于复杂，可能增加维护成本',
                'probability': '中',
                'impact': '中'
            })
        
        # 团队风险
        team_info = project_info.get('team_info', {})
        experience_level = team_info.get('experience_level', '')
        if experience_level == '初级':
            risk_factors.append({
                'type': '团队风险',
                'description': '团队经验不足，可能影响项目质量',
                'probability': '高',
                'impact': '高'
            })
        
        # 时间风险
        duration = self.calculate_project_duration(project_info)
        if duration > 180:  # 超过6个月
            risk_factors.append({
                'type': '时间风险',
                'description': '项目周期过长，需求变更风险增加',
                'probability': '高',
                'impact': '高'
            })
        
        return risk_factors
    
    def build_technical_context(self, project_info):
        """
        构建技术上下文
        """
        tech_stack = project_info.get('tech_stack', {})
        
        technical_context = {
            'architecture_pattern': tech_stack.get('architecture_pattern'),
            'frontend_technologies': tech_stack.get('frontend_tech', []),
            'backend_technologies': tech_stack.get('backend_tech', []),
            'database_technologies': tech_stack.get('database_tech', []),
            'devops_technologies': tech_stack.get('devops_tech', []),
            'testing_technologies': tech_stack.get('testing_tech', []),
            'third_party_libraries': tech_stack.get('third_party_libs', []),
            'deployment_environment': tech_stack.get('deployment_env', []),
            'communication_protocols': tech_stack.get('communication_protocols', []),
            'technical_constraints': self.identify_technical_constraints(tech_stack),
            'technical_recommendations': self.generate_technical_recommendations(tech_stack)
        }
        
        return technical_context
    
    def identify_technical_constraints(self, tech_stack):
        """
        识别技术约束
        """
        constraints = []
        
        # 数据库约束
        databases = tech_stack.get('database_tech', [])
        if 'MySQL' in databases and 'PostgreSQL' in databases:
            constraints.append('需要处理多种数据库的兼容性问题')
        
        # 部署环境约束
        deployment_env = tech_stack.get('deployment_env', [])
        if 'AWS' in deployment_env and 'Azure' in deployment_env:
            constraints.append('需要考虑多云部署的复杂性')
        
        # 技术栈约束
        frontend_tech = tech_stack.get('frontend_tech', [])
        backend_tech = tech_stack.get('backend_tech', [])
        
        if 'React' in frontend_tech and 'Java' in backend_tech:
            constraints.append('前后端技术栈差异较大，需要统一接口规范')
        
        return constraints
    
    def generate_technical_recommendations(self, tech_stack):
        """
        生成技术建议
        """
        recommendations = []
        
        # 前端建议
        frontend_tech = tech_stack.get('frontend_tech', [])
        if not frontend_tech:
            recommendations.append('建议选择现代前端框架，如React或Vue.js')
        elif len(frontend_tech) > 2:
            recommendations.append('建议简化前端技术栈，降低维护成本')
        
        # 后端建议
        backend_tech = tech_stack.get('backend_tech', [])
        if not backend_tech:
            recommendations.append('建议选择成熟的后端技术栈')
        
        # 测试建议
        testing_tech = tech_stack.get('testing_tech', [])
        if not testing_tech:
            recommendations.append('建议添加自动化测试工具，确保代码质量')
        
        # DevOps建议
        devops_tech = tech_stack.get('devops_tech', [])
        if not devops_tech:
            recommendations.append('建议采用DevOps实践，提升部署效率')
        
        return recommendations
    
    def build_team_context(self, project_info):
        """
        构建团队上下文
        """
        team_info = project_info.get('team_info', {})
        
        team_context = {
            'team_name': team_info.get('team_name'),
            'team_size': team_info.get('team_size'),
            'team_structure': team_info.get('roles_distribution', {}),
            'skill_matrix': team_info.get('skill_matrix', {}),
            'experience_level': team_info.get('experience_level'),
            'working_model': team_info.get('working_model'),
            'time_zone': team_info.get('time_zone'),
            'communication_tools': team_info.get('communication_tools', []),
            'team_capacity': self.calculate_team_capacity(team_info),
            'skill_gaps': self.identify_skill_gaps(team_info),
            'collaboration_challenges': self.identify_collaboration_challenges(team_info)
        }
        
        return team_context
    
    def calculate_team_capacity(self, team_info):
        """
        计算团队能力
        """
        roles_distribution = team_info.get('roles_distribution', {})
        
        # 角色权重
        role_weights = {
            'developer': 1.0,
            'designer': 0.8,
            'tester': 0.9,
            'manager': 0.7,
            'architect': 0.8
        }
        
        total_capacity = 0
        for role, count in roles_distribution.items():
            weight = role_weights.get(role, 0.5)
            total_capacity += weight * count
        
        return {
            'total_capacity': total_capacity,
            'effective_team_size': int(total_capacity),
            'capacity_breakdown': {
                role: role_weights.get(role, 0.5) * count
                for role, count in roles_distribution.items()
            }
        }
    
    def identify_skill_gaps(self, team_info):
        """
        识别技能缺口
        """
        skill_matrix = team_info.get('skill_matrix', {})
        project_type = team_info.get('project_type', '')
        
        # 定义项目类型所需的技能
        required_skills = {
            '软件开发': ['编程', '算法', '数据库', '版本控制'],
            '移动应用': ['移动开发', 'UI设计', '性能优化', '移动测试'],
            '数据分析': ['数据处理', '统计分析', '机器学习', '可视化'],
            '人工智能': ['机器学习', '深度学习', '数学基础', '编程'],
            '系统集成': ['系统集成', '网络协议', '安全', '中间件']
        }
        
        required = required_skills.get(project_type, [])
        skill_gaps = []
        
        for skill in required:
            current_level = skill_matrix.get(skill, 0)
            if current_level < 3:  # 假设技能等级1-5，3为合格
                skill_gaps.append({
                    'skill': skill,
                    'current_level': current_level,
                    'required_level': 3,
                    'gap': 3 - current_level
                })
        
        return skill_gaps
    
    def identify_collaboration_challenges(self, team_info):
        """
        识别协作挑战
        """
        challenges = []
        
        working_model = team_info.get('working_model', '')
        if working_model == '远程':
            challenges.append({
                'type': '沟通挑战',
                'description': '远程团队可能面临沟通效率问题',
                'mitigation': '建立定期沟通机制，使用协作工具'
            })
        
        team_size = team_info.get('team_size', 0)
        if team_size > 15:
            challenges.append({
                'type': '协调挑战',
                'description': '大型团队协调复杂度高',
                'mitigation': '分小组管理，明确职责分工'
            })
        
        time_zone = team_info.get('time_zone', '')
        if time_zone and time_zone != 'UTC+8':
            challenges.append({
                'type': '时区挑战',
                'description': '跨时区协作可能影响效率',
                'mitigation': '安排重叠工作时间，异步协作'
            })
        
        return challenges
    
    def build_domain_context(self, project_info):
        """
        构建领域上下文
        """
        project_type = project_info.get('basic_info', {}).get('project_type', '')
        project_description = project_info.get('basic_info', {}).get('project_description', '')
        
        domain_context = {
            'domain_type': self.map_project_to_domain(project_type),
            'industry_standards': self.get_industry_standards(project_type),
            'regulatory_requirements': self.get_regulatory_requirements(project_type),
            'best_practices': self.get_best_practices(project_type),
            'common_challenges': self.get_common_challenges(project_type),
            'domain_keywords': self.extract_domain_keywords(project_description)
        }
        
        return domain_context
    
    def map_project_to_domain(self, project_type):
        """
        将项目类型映射到领域
        """
        domain_mapping = {
            '软件开发': '软件工程',
            '系统集成': '企业集成',
            '移动应用': '移动开发',
            'Web应用': 'Web开发',
            '数据分析': '数据科学',
            '人工智能': '机器学习',
            '物联网': 'IoT',
            '区块链': '分布式系统',
            '政府项目': '政务系统',
            '企业应用': '企业软件'
        }
        
        return domain_mapping.get(project_type, '通用软件')
    
    def get_industry_standards(self, project_type):
        """
        获取行业标准
        """
        standards = {
            '软件开发': ['ISO/IEC 12207', 'CMMI', 'ISO 9001'],
            '系统集成': ['ISO/IEC 27001', 'TOGAF', 'ITIL'],
            '移动应用': ['iOS Human Interface Guidelines', 'Material Design'],
            'Web应用': ['W3C standards', 'Web Content Accessibility Guidelines'],
            '数据分析': ['GDPR', 'CCPA', 'ISO 27001'],
            '人工智能': ['IEEE Ethically Aligned Design', 'EU AI Act'],
            '政府项目': ['e-Government standards', 'ISO/IEC 27001']
        }
        
        return standards.get(project_type, ['ISO/IEC 27001', 'ISO 9001'])
    
    def get_regulatory_requirements(self, project_type):
        """
        获取法规要求
        """
        regulations = {
            '政府项目': ['政府采购法', '网络安全法', '数据安全法'],
            '数据分析': ['GDPR', 'CCPA', '个人信息保护法'],
            '金融应用': ['支付安全标准', '金融数据安全规范'],
            '医疗应用': ['HIPAA', '医疗器械软件规范'],
            '教育应用': ['教育数据保护规范', '未成年人保护法']
        }
        
        return regulations.get(project_type, ['网络安全法', '数据安全法'])
    
    def get_best_practices(self, project_type):
        """
        获取最佳实践
        """
        practices = {
            '软件开发': ['敏捷开发', '代码审查', '持续集成', '测试驱动开发'],
            '系统集成': ['模块化设计', '接口标准化', '数据一致性', '错误处理'],
            '移动应用': ['响应式设计', '性能优化', '用户体验设计', '安全加固'],
            'Web应用': ['响应式设计', 'SEO优化', '性能优化', '安全防护'],
            '数据分析': ['数据清洗', '特征工程', '模型验证', '结果解释'],
            '人工智能': ['数据质量', '模型可解释性', '伦理考虑', '持续监控']
        }
        
        return practices.get(project_type, ['需求分析', '设计评审', '测试验证', '文档管理'])
    
    def get_common_challenges(self, project_type):
        """
        获取常见挑战
        """
        challenges = {
            '软件开发': ['需求变更', '技术债务', '进度延期', '质量问题'],
            '系统集成': ['接口兼容', '数据迁移', '性能瓶颈', '安全风险'],
            '移动应用': ['设备兼容', '性能优化', '用户体验', '应用商店审核'],
            'Web应用': ['浏览器兼容', '性能优化', '安全漏洞', 'SEO优化'],
            '数据分析': ['数据质量', '模型过拟合', '结果解释', '隐私保护'],
            '人工智能': ['数据偏见', '模型可解释性', '计算资源', '伦理问题']
        }
        
        return challenges.get(project_type, ['需求管理', '技术选型', '团队协作', '质量控制'])
    
    def extract_domain_keywords(self, project_description):
        """
        提取领域关键词
        """
        # 简单的关键词提取
        domain_keywords = []
        
        # 领域相关关键词
        domain_word_lists = {
            '软件开发': ['开发', '编程', '软件', '系统', '应用'],
            '数据分析': ['数据', '分析', '统计', '挖掘', '可视化'],
            '人工智能': ['AI', '机器学习', '深度学习', '算法', '模型'],
            '移动应用': ['移动', 'APP', 'iOS', 'Android', '用户体验'],
            'Web应用': ['Web', '网站', '前端', '后端', '浏览器']
        }
        
        for domain, keywords in domain_word_lists.items():
            for keyword in keywords:
                if keyword in project_description:
                    domain_keywords.append(keyword)
        
        return list(set(domain_keywords))  # 去重
    
    def build_knowledge_context(self, knowledge_results):
        """
        构建知识上下文
        """
        if not knowledge_results:
            return {
                'available_knowledge': [],
                'knowledge_categories': {},
                'knowledge_quality': 'low',
                'knowledge_coverage': 'insufficient'
            }
        
        knowledge_context = {
            'available_knowledge': knowledge_results,
            'knowledge_categories': self.categorize_knowledge(knowledge_results),
            'knowledge_quality': self.assess_knowledge_quality(knowledge_results),
            'knowledge_coverage': self.assess_knowledge_coverage(knowledge_results),
            'knowledge_gaps': self.identify_knowledge_gaps(knowledge_results)
        }
        
        return knowledge_context
    
    def categorize_knowledge(self, knowledge_results):
        """
        分类知识
        """
        categories = {
            '技术知识': [],
            '业务知识': [],
            '最佳实践': [],
            '案例研究': [],
            '标准规范': []
        }
        
        for knowledge in knowledge_results:
            knowledge_type = knowledge.get('type', 'general')
            if knowledge_type in categories:
                categories[knowledge_type].append(knowledge)
            else:
                categories['技术知识'].append(knowledge)
        
        return categories
    
    def assess_knowledge_quality(self, knowledge_results):
        """
        评估知识质量
        """
        if not knowledge_results:
            return 'low'
        
        # 计算平均质量分数
        total_score = 0
        count = 0
        
        for knowledge in knowledge_results:
            quality_score = knowledge.get('quality_score', 0)
            if quality_score > 0:
                total_score += quality_score
                count += 1
        
        if count == 0:
            return 'unknown'
        
        avg_score = total_score / count
        
        if avg_score >= 4.0:
            return 'high'
        elif avg_score >= 3.0:
            return 'medium'
        else:
            return 'low'
    
    def assess_knowledge_coverage(self, knowledge_results):
        """
        评估知识覆盖度
        """
        if not knowledge_results:
            return 'insufficient'
        
        # 检查知识覆盖的领域
        covered_areas = set()
        for knowledge in knowledge_results:
            areas = knowledge.get('areas', [])
            covered_areas.update(areas)
        
        # 期望覆盖的领域
        expected_areas = {
            '技术架构', '开发实践', '测试方法', '部署运维',
            '项目管理', '质量保证', '安全规范', '用户体验'
        }
        
        coverage_ratio = len(covered_areas & expected_areas) / len(expected_areas)
        
        if coverage_ratio >= 0.8:
            return 'comprehensive'
        elif coverage_ratio >= 0.6:
            return 'adequate'
        elif coverage_ratio >= 0.4:
            return 'partial'
        else:
            return 'insufficient'
    
    def identify_knowledge_gaps(self, knowledge_results):
        """
        识别知识缺口
        """
        if not knowledge_results:
            return ['所有领域都缺乏知识']
        
        # 分析知识覆盖的领域
        covered_areas = set()
        for knowledge in knowledge_results:
            areas = knowledge.get('areas', [])
            covered_areas.update(areas)
        
        # 期望覆盖的领域
        expected_areas = {
            '技术架构', '开发实践', '测试方法', '部署运维',
            '项目管理', '质量保证', '安全规范', '用户体验'
        }
        
        gaps = expected_areas - covered_areas
        
        return list(gaps)
    
    def build_template_context(self, template_info):
        """
        构建模板上下文
        """
        if not template_info:
            return {
                'template_available': False,
                'template_type': 'none',
                'format_requirements': {},
                'content_structure': {}
            }
        
        template_context = {
            'template_available': True,
            'template_type': template_info.get('type', 'unknown'),
            'format_requirements': template_info.get('format_rules', {}),
            'content_structure': template_info.get('structure', {}),
            'placeholders': template_info.get('placeholders', []),
            'style_guidelines': template_info.get('styles', {}),
            'compliance_requirements': template_info.get('compliance', {})
        }
        
        return template_context
```

---

## 7. 质量控制与保证

### 7.1 质量控制架构

```mermaid
graph TB
    subgraph 质量检查层
        A[格式检查器]
        B[内容验证器]
        C[一致性检查器]
        D[合规性检查器]
    end
    
    subgraph 质量评估层
        E[质量评分器]
        F[问题分类器]
        G[影响评估器]
        H[趋势分析器]
    end
    
    subgraph 质量改进层
        I[自动修复器]
        J[建议生成器]
        K[优化推荐器]
        L[学习引擎]
    end
    
    subgraph 质量报告层
        M[质量报告生成器]
        N[可视化仪表板]
        O[告警系统]
        P[导出服务]
    end
    
    A --> E
    B --> E
    C --> F
    D --> F
    E --> G
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
    N --> O
    O --> P
```

### 7.2 格式检查器

#### 7.2.1 文档格式检查

```python
class DocumentFormatChecker:
    def __init__(self):
        self.format_rules = self.load_format_rules()
        self.ocr_service = OCRService()
        self.template_analyzer = TemplateAnalyzer()
    
    def load_format_rules(self):
        """
        加载格式规则
        """
        return {
            'document_structure': {
                'required_sections': ['引言', '正文', '结论'],
                'section_hierarchy': {
                    'max_depth': 4,
                    'numbering_style': 'hierarchical'
                },
                'page_layout': {
                    'margins': {'top': 2.5, 'bottom': 2.5, 'left': 3.0, 'right': 2.0},
                    'line_spacing': 1.5,
                    'font_size': {'base': 12, 'heading1': 16, 'heading2': 14}
                }
            },
            'text_formatting': {
                'font_consistency': True,
                'paragraph_spacing': {'before': 6, 'after': 6},
                'heading_styles': {
                    'heading1': {'bold': True, 'size': 16, 'spacing_after': 12},
                    'heading2': {'bold': True, 'size': 14, 'spacing_after': 10},
                    'heading3': {'bold': True, 'size': 13, 'spacing_after': 8}
                }
            },
            'table_formatting': {
                'border_consistency': True,
                'header_formatting': {'bold': True, 'alignment': 'center'},
                'cell_padding': 4,
                'alternating_rows': False
            },
            'image_formatting': {
                'resolution_min': 300,
                'placement_consistency': True,
                'caption_required': True,
                'format_allowed': ['PNG', 'JPEG', 'GIF']
            }
        }
    
    def check_document_format(self, document_path, template_info=None):
        """
        检查文档格式
        """
        # 1. 使用OCR分析文档结构
        ocr_result = self.ocr_service.process_document(document_path, {
            'extract_text': True,
            'analyze_structure': True,
            'extract_tables': True
        })
        
        # 2. 如果有模板信息，进行模板对比
        if template_info:
            template_comparison = self.compare_with_template(ocr_result, template_info)
        else:
            template_comparison = None
        
        # 3. 执行格式检查
        format_check_result = {
            'document_structure': self.check_document_structure(ocr_result),
            'text_formatting': self.check_text_formatting(ocr_result),
            'table_formatting': self.check_table_formatting(ocr_result),
            'image_formatting': self.check_image_formatting(ocr_result),
            'template_comparison': template_comparison
        }
        
        # 4. 计算总体格式分数
        overall_score = self.calculate_format_score(format_check_result)
        format_check_result['overall_score'] = overall_score
        
        return format_check_result
    
    def check_document_structure(self, ocr_result):
        """
        检查文档结构
        """
        structure_issues = []
        structure_score = 100
        
        # 获取文档结构
        document_structure = ocr_result.get('structure', {})
        sections = document_structure.get('sections', [])
        headings = document_structure.get('headings', [])
        
        # 检查必需章节
        required_sections = self.format_rules['document_structure']['required_sections']
        found_sections = [section.get('title', '') for section in sections]
        
        for required_section in required_sections:
            if not any(required_section in found_section for found_section in found_sections):
                structure_issues.append({
                    'type': 'missing_section',
                    'severity': 'high',
                    'message': f'缺少必需章节: {required_section}',
                    'suggestion': f'建议添加{required_section}章节'
                })
                structure_score -= 20
        
        # 检查章节层次
        max_depth = self.format_rules['document_structure']['section_hierarchy']['max_depth']
        heading_levels = [heading.get('level', 0) for heading in headings]
        
        if heading_levels and max(heading_levels) > max_depth:
            structure_issues.append({
                'type': 'excessive_depth',
                'severity': 'medium',
                'message': f'章节层次过深，最大深度为{max(heading_levels)}，建议不超过{max_depth}',
                'suggestion': '简化章节结构，减少嵌套层次'
            })
            structure_score -= 10
        
        # 检查编号一致性
        numbering_issues = self.check_heading_numbering(headings)
        structure_issues.extend(numbering_issues)
        structure_score -= len(numbering_issues) * 5
        
        return {
            'issues': structure_issues,
            'score': max(0, structure_score),
            'details': {
                'sections_count': len(sections),
                'headings_count': len(headings),
                'max_depth': max(heading_levels) if heading_levels else 0
            }
        }
    
    def check_heading_numbering(self, headings):
        """
        检查标题编号
        """
        numbering_issues = []
        
        # 按位置排序标题
        sorted_headings = sorted(headings, key=lambda x: x.get('position', 0))
        
        # 检查编号连续性
        expected_level = 1
        for heading in sorted_headings:
            level = heading.get('level', 1)
            
            if level > expected_level + 1:
                numbering_issues.append({
                    'type': 'numbering_gap',
                    'severity': 'medium',
                    'message': f'标题编号跳跃，从{expected_level}直接到{level}',
                    'suggestion': '检查标题层次，确保编号连续',
                    'location': heading.get('text', '')
                })
            
            expected_level = level
        
        return numbering_issues
    
    def check_text_formatting(self, ocr_result):
        """
        检查文本格式
        """
        formatting_issues = []
        formatting_score = 100
        
        # 获取文本块
        text_blocks = ocr_result.get('text_blocks', [])
        
        # 检查字体一致性
        font_issues = self.check_font_consistency(text_blocks)
        formatting_issues.extend(font_issues)
        formatting_score -= len(font_issues) * 3
        
        # 检查段落间距
        spacing_issues = self.check_paragraph_spacing(text_blocks)
        formatting_issues.extend(spacing_issues)
        formatting_score -= len(spacing_issues) * 2
        
        # 检查标题样式
        heading_issues = self.check_heading_styles(text_blocks)
        formatting_issues.extend(heading_issues)
        formatting_score -= len(heading_issues) * 5
        
        return {
            'issues': formatting_issues,
            'score': max(0, formatting_score),
            'details': {
                'text_blocks_count': len(text_blocks),
                'font_types': self.get_font_types(text_blocks),
                'average_spacing': self.calculate_average_spacing(text_blocks)
            }
        }
    
    def check_font_consistency(self, text_blocks):
        """
        检查字体一致性
        """
        font_issues = []
        font_usage = {}
        
        # 统计字体使用情况
        for block in text_blocks:
            font_name = block.get('font_name', 'Unknown')
            font_size = block.get('font_size', 12)
            font_key = f"{font_name}_{font_size}"
            
            if font_key not in font_usage:
                font_usage[font_key] = {
                    'count': 0,
                    'blocks': []
                }
            
            font_usage[font_key]['count'] += 1
            font_usage[font_key]['blocks'].append(block)
        
        # 检查是否有过多种字体
        if len(font_usage) > 5:
            font_issues.append({
                'type': 'excessive_fonts',
                'severity': 'medium',
                'message': f'文档中使用了{len(font_usage)}种不同的字体，建议统一字体样式',
                'suggestion': '使用标准字体，减少字体种类',
                'details': list(font_usage.keys())
            })
        
        return font_issues
    
    def check_paragraph_spacing(self, text_blocks):
        """
        检查段落间距
        """
        spacing_issues = []
        
        # 获取段落间距信息
        spacing_values = []
        for i, block in enumerate(text_blocks):
            if i > 0:
                prev_block = text_blocks[i-1]
                current_block = block
                
                # 计算段落间距
                prev_bottom = prev_block.get('bbox', [0, 0, 0, 0])[3]
                current_top = current_block.get('bbox', [0, 0, 0, 0])[1]
                spacing = current_top - prev_bottom
                
                if spacing > 0:
                    spacing_values.append(spacing)
        
        # 检查间距一致性
        if spacing_values:
            avg_spacing = sum(spacing_values) / len(spacing_values)
            variance = sum((x - avg_spacing) ** 2 for x in spacing_values) / len(spacing_values)
            std_dev = variance ** 0.5
            
            # 如果标准差过大，说明间距不一致
            if std_dev > avg_spacing * 0.3:
                spacing_issues.append({
                    'type': 'inconsistent_spacing',
                    'severity': 'low',
                    'message': f'段落间距不一致，平均间距{avg_spacing:.1f}，标准差{std_dev:.1f}',
                    'suggestion': '统一段落间距，提高文档美观度'
                })
        
        return spacing_issues
    
    def check_heading_styles(self, text_blocks):
        """
        检查标题样式
        """
        heading_issues = []
        heading_rules = self.format_rules['text_formatting']['heading_styles']
        
        # 识别标题块
        heading_blocks = [
            block for block in text_blocks 
            if block.get('is_heading', False) or block.get('style_name', '').startswith('Heading')
        ]
        
        for block in heading_blocks:
            style_name = block.get('style_name', '')
            font_size = block.get('font_size', 12)
            is_bold = block.get('bold', False)
            
            # 检查标题级别对应的样式
            if 'Heading1' in style_name or style_name == '标题1':
                expected_size = heading_rules['heading1']['size']
                expected_bold = heading_rules['heading1']['bold']
                
                if font_size != expected_size:
                    heading_issues.append({
                        'type': 'heading_size_mismatch',
                        'severity': 'medium',
                        'message': f'一级标题字体大小不匹配，实际{font_size}，期望{expected_size}',
                        'suggestion': f'将一级标题字体大小设置为{expected_size}',
                        'location': block.get('text', '')
                    })
                
                if is_bold != expected_bold:
                    heading_issues.append({
                        'type': 'heading_bold_mismatch',
                        'severity': 'low',
                        'message': f'一级标题粗体设置不匹配，实际{is_bold}，期望{expected_bold}',
                        'suggestion': f'将一级标题粗体设置为{expected_bold}',
                        'location': block.get('text', '')
                    })
        
        return heading_issues
    
    def check_table_formatting(self, ocr_result):
        """
        检查表格格式
        """
        table_issues = []
        table_score = 100
        
        # 获取表格信息
        tables = ocr_result.get('tables', [])
        
        for i, table in enumerate(tables):
            # 检查边框一致性
            border_issues = self.check_table_borders(table)
            table_issues.extend(border_issues)
            table_score -= len(border_issues) * 3
            
            # 检查表头格式
            header_issues = self.check_table_header(table)
            table_issues.extend(header_issues)
            table_score -= len(header_issues) * 2
            
            # 检查单元格内边距
            padding_issues = self.check_cell_padding(table)
            table_issues.extend(padding_issues)
            table_score -= len(padding_issues) * 1
        
        return {
            'issues': table_issues,
            'score': max(0, table_score),
            'details': {
                'tables_count': len(tables),
                'average_rows': sum(len(t.get('rows', [])) for t in tables) / len(tables) if tables else 0,
                'average_columns': sum(len(t.get('rows', [[]])[0]) for t in tables) / len(tables) if tables else 0
            }
        }
    
    def check_table_borders(self, table):
        """
        检查表格边框
        """
        border_issues = []
        
        # 检查边框一致性
        border_consistency = table.get('border_consistency', True)
        if not border_consistency:
            border_issues.append({
                'type': 'inconsistent_borders',
                'severity': 'medium',
                'message': '表格边框不一致',
                'suggestion': '统一表格边框样式',
                'table_index': table.get('index', 0)
            })
        
        return border_issues
    
    def check_table_header(self, table):
        """
        检查表头格式
        """
        header_issues = []
        rows = table.get('rows', [])
        
        if rows:
            header_row = rows[0]
            header_formatting = table.get('header_formatting', {})
            
            # 检查表头是否粗体
            expected_bold = header_formatting.get('bold', True)
            for cell in header_row:
                is_bold = cell.get('bold', False)
                if is_bold != expected_bold:
                    header_issues.append({
                        'type': 'header_format_mismatch',
                        'severity': 'low',
                        'message': f'表头单元格粗体设置不匹配，实际{is_bold}，期望{expected_bold}',
                        'suggestion': '统一表头格式，使用粗体',
                        'table_index': table.get('index', 0),
                        'cell_content': cell.get('text', '')
                    })
        
        return header_issues
    
    def check_cell_padding(self, table):
        """
        检查单元格内边距
        """
        padding_issues = []
        expected_padding = self.format_rules['table_formatting']['cell_padding']
        
        # 这里需要根据实际的OCR结果来检查
        # 简化实现，假设表格有padding信息
        cell_padding = table.get('cell_padding', 0)
        
        if cell_padding != expected_padding:
            padding_issues.append({
                'type': 'cell_padding_mismatch',
                'severity': 'low',
                'message': f'单元格内边距不匹配，实际{cell_padding}，期望{expected_padding}',
                'suggestion': f'调整单元格内边距为{expected_padding}',
                'table_index': table.get('index', 0)
            })
        
        return padding_issues
    
    def check_image_formatting(self, ocr_result):
        """
        检查图像格式
        """
        image_issues = []
        image_score = 100
        
        # 获取图像信息
        images = ocr_result.get('images', [])
        
        for i, image in enumerate(images):
            # 检查分辨率
            resolution_issues = self.check_image_resolution(image)
            image_issues.extend(resolution_issues)
            image_score -= len(resolution_issues) * 5
            
            # 检查格式
            format_issues = self.check_image_format(image)
            image_issues.extend(format_issues)
            image_score -= len(format_issues) * 3
            
            # 检查标题
            caption_issues = self.check_image_caption(image)
            image_issues.extend(caption_issues)
            image_score -= len(caption_issues) * 2
        
        return {
            'issues': image_issues,
            'score': max(0, image_score),
            'details': {
                'images_count': len(images),
                'formats': [img.get('format', 'Unknown') for img in images],
                'average_resolution': self.calculate_average_resolution(images)
            }
        }
    
    def check_image_resolution(self, image):
        """
        检查图像分辨率
        """
        resolution_issues = []
        min_resolution = self.format_rules['image_formatting']['resolution_min']
        
        resolution = image.get('resolution', 0)
        if resolution < min_resolution:
            resolution_issues.append({
                'type': 'low_resolution',
                'severity': 'medium',
                'message': f'图像分辨率过低，实际{resolution}DPI，最低要求{min_resolution}DPI',
                'suggestion': '使用高分辨率图像，确保打印质量',
                'image_index': image.get('index', 0)
            })
        
        return resolution_issues
    
    def check_image_format(self, image):
        """
        检查图像格式
        """
        format_issues = []
        allowed_formats = self.format_rules['image_formatting']['format_allowed']
        
        image_format = image.get('format', 'Unknown')
        if image_format not in allowed_formats:
            format_issues.append({
                'type': 'unsupported_format',
                'severity': 'medium',
                'message': f'不支持的图像格式: {image_format}',
                'suggestion': f'使用支持的格式: {", ".join(allowed_formats)}',
                'image_index': image.get('index', 0)
            })
        
        return format_issues
    
    def check_image_caption(self, image):
        """
        检查图像标题
        """
        caption_issues = []
        caption_required = self.format_rules['image_formatting']['caption_required']
        
        has_caption = bool(image.get('caption', ''))
        
        if caption_required and not has_caption:
            caption_issues.append({
                'type': 'missing_caption',
                'severity': 'low',
                'message': '图像缺少标题',
                'suggestion': '为图像添加描述性标题',
                'image_index': image.get('index', 0)
            })
        
        return caption_issues
    
    def compare_with_template(self, ocr_result, template_info):
        """
        与模板对比
        """
        comparison_issues = []
        comparison_score = 100
        
        # 获取模板格式规则
        template_format_rules = template_info.get('format_rules', {})
        
        # 对比文档结构
        structure_comparison = self.compare_structure(ocr_result, template_format_rules)
        comparison_issues.extend(structure_comparison['issues'])
        comparison_score -= structure_comparison['penalty']
        
        # 对比样式
        style_comparison = self.compare_styles(ocr_result, template_format_rules)
        comparison_issues.extend(style_comparison['issues'])
        comparison_score -= style_comparison['penalty']
        
        return {
            'issues': comparison_issues,
            'score': max(0, comparison_score),
            'template_match_percentage': 100 - comparison_score
        }
    
    def compare_structure(self, ocr_result, template_format_rules):
        """
        对比文档结构
        """
        comparison_issues = []
        penalty = 0
        
        # 获取文档和模板的结构
        document_structure = ocr_result.get('structure', {})
        template_structure = template_format_rules.get('document_structure', {})
        
        # 对比必需章节
        required_sections = template_structure.get('required_sections', [])
        document_sections = [section.get('title', '') for section in document_structure.get('sections', [])]
        
        for required_section in required_sections:
            if not any(required_section in doc_section for doc_section in document_sections):
                comparison_issues.append({
                    'type': 'template_missing_section',
                    'severity': 'high',
                    'message': f'模板要求章节缺失: {required_section}',
                    'suggestion': f'添加{required_section}章节以符合模板要求'
                })
                penalty += 15
        
        return {
            'issues': comparison_issues,
            'penalty': penalty
        }
    
    def compare_styles(self, ocr_result, template_format_rules):
        """
        对比样式
        """
        comparison_issues = []
        penalty = 0
        
        # 获取文档和模板的样式规则
        text_blocks = ocr_result.get('text_blocks', [])
        template_styles = template_format_rules.get('text_formatting', {})
        
        # 对比字体大小
        template_font_size = template_styles.get('font_size', {})
        if template_font_size:
            base_size = template_font_size.get('base', 12)
            
            # 检查正文字体大小
            for block in text_blocks:
                if not block.get('is_heading', False):
                    font_size = block.get('font_size', 12)
                    if abs(font_size - base_size) > 1:
                        comparison_issues.append({
                            'type': 'template_font_size_mismatch',
                            'severity': 'medium',
                            'message': f'正文字体大小与模板不匹配，实际{font_size}，期望{base_size}',
                            'suggestion': f'调整正文字体大小为{base_size}',
                            'location': block.get('text', '')[:50] + '...'
                        })
                        penalty += 5
        
        return {
            'issues': comparison_issues,
            'penalty': penalty
        }
    
    def calculate_format_score(self, format_check_result):
        """
        计算总体格式分数
        """
        scores = []
        
        # 获取各项检查的分数
        for check_type, check_result in format_check_result.items():
            if isinstance(check_result, dict) and 'score' in check_result:
                scores.append(check_result['score'])
        
        # 计算平均分
        if scores:
            return sum(scores) / len(scores)
        else:
            return 0
    
    def get_font_types(self, text_blocks):
        """
        获取字体类型
        """
        font_types = set()
        for block in text_blocks:
            font_name = block.get('font_name', 'Unknown')
            font_types.add(font_name)
        
        return list(font_types)
    
    def calculate_average_spacing(self, text_blocks):
        """
        计算平均间距
        """
        spacing_values = []
        
        for i, block in enumerate(text_blocks):
            if i > 0:
                prev_block = text_blocks[i-1]
                current_block = block
                
                prev_bottom = prev_block.get('bbox', [0, 0, 0, 0])[3]
                current_top = current_block.get('bbox', [0, 0, 0, 0])[1]
                spacing = current_top - prev_bottom
                
                if spacing > 0:
                    spacing_values.append(spacing)
        
        if spacing_values:
            return sum(spacing_values) / len(spacing_values)
        else:
            return 0
    
    def calculate_average_resolution(self, images):
        """
        计算平均分辨率
        """
        if not images:
            return 0
        
        resolutions = [img.get('resolution', 0) for img in images]
        valid_resolutions = [r for r in resolutions if r > 0]
        
        if valid_resolutions:
            return sum(valid_resolutions) / len(valid_resolutions)
        else:
            return 0
```

### 7.3 内容验证器

#### 7.3.1 内容质量验证

```python
class ContentValidator:
    def __init__(self):
        self.quality_metrics = self.load_quality_metrics()
        self.llm_client = self.load_llm_client()
        self.knowledge_retriever = KnowledgeRetriever()
    
    def load_quality_metrics(self):
        """
        加载质量指标
        """
        return {
            'completeness': {
                'weight': 0.25,
                'threshold': 0.8,
                'description': '内容完整性'
            },
            'accuracy': {
                'weight': 0.30,
                'threshold': 0.85,
                'description': '内容准确性'
            },
            'clarity': {
                'weight': 0.20,
                'threshold': 0.75,
                'description': '内容清晰度'
            },
            'relevance': {
                'weight': 0.15,
                'threshold': 0.80,
                'description': '内容相关性'
            },
            'consistency': {
                'weight': 0.10,
                'threshold': 0.90,
                'description': '内容一致性'
            }
        }
    
    def validate_content(self, document_content, project_info, template_info=None):
        """
        验证内容质量
        """
        validation_result = {
            'overall_score': 0,
            'metric_scores': {},
            'issues': [],
            'suggestions': [],
            'detailed_analysis': {}
        }
        
        # 1. 计算各项质量指标
        for metric_name, metric_config in self.quality_metrics.items():
            metric_score = self.calculate_metric_score(
                metric_name, document_content, project_info, template_info
            )
            
            validation_result['metric_scores'][metric_name] = {
                'score': metric_score,
                'weight': metric_config['weight'],
                'threshold': metric_config['threshold'],
                'description': metric_config['description'],
                'passed': metric_score >= metric_config['threshold']
            }
        
        # 2. 计算总体分数
        validation_result['overall_score'] = self.calculate_overall_score(
            validation_result['metric_scores']
        )
        
        # 3. 识别问题和建议
        issues_and_suggestions = self.identify_issues_and_suggestions(
            validation_result['metric_scores'], document_content
        )
        validation_result['issues'] = issues_and_suggestions['issues']
        validation_result['suggestions'] = issues_and_suggestions['suggestions']
        
        # 4. 详细分析
        validation_result['detailed_analysis'] = self.perform_detailed_analysis(
            document_content, project_info
        )
        
        return validation_result
    
    def calculate_metric_score(self, metric_name, document_content, project_info, template_info):
        """
        计算特定指标的分数
        """
        if metric_name == 'completeness':
            return self.calculate_completeness_score(document_content, template_info)
        elif metric_name == 'accuracy':
            return self.calculate_accuracy_score(document_content, project_info)
        elif metric_name == 'clarity':
            return self.calculate_clarity_score(document_content)
        elif metric_name == 'relevance':
            return self.calculate_relevance_score(document_content, project_info)
        elif metric_name == 'consistency':
            return self.calculate_consistency_score(document_content)
        else:
            return 0.0
    
    def calculate_completeness_score(self, document_content, template_info):
        """
        计算完整性分数
        """
        completeness_score = 0.0
        
        # 1. 基于模板的完整性检查
        if template_info:
            template_completeness = self.check_template_completeness(document_content, template_info)
            completeness_score += template_completeness * 0.6
        
        # 2. 基于内容长度的完整性检查
        length_completeness = self.check_length_completeness(document_content)
        completeness_score += length_completeness * 0.2
        
        # 3. 基于章节结构的完整性检查
        structure_completeness = self.check_structure_completeness(document_content)
        completeness_score += structure_completeness * 0.2
        
        return min(1.0, completeness_score)
    
    def check_template_completeness(self, document_content, template_info):
        """
        检查模板完整性
        """
        placeholders = template_info.get('placeholders', [])
        if not placeholders:
            return 1.0  # 没有占位符，认为完整
        
        filled_placeholders = 0
        total_placeholders = len(placeholders)
        
        for placeholder in placeholders:
            placeholder_name = placeholder.get('name', '')
            if placeholder_name in document_content:
                filled_placeholders += 1
        
        return filled_placeholders / total_placeholders
    
    def check_length_completeness(self, document_content):
        """
        检查长度完整性
        """
        content_length = len(document_content)
        
        # 基于内容长度的简单评估
        if content_length < 500:
            return 0.3
        elif content_length < 1000:
            return 0.6
        elif content_length < 2000:
            return 0.8
        else:
            return 1.0
    
    def check_structure_completeness(self, document_content):
        """
        检查结构完整性
        """
        # 简单的结构完整性检查
        has_introduction = any(keyword in document_content.lower() for keyword in ['引言', '介绍', '概述'])
        has_body = len(document_content) > 500  # 简单假设正文长度
        has_conclusion = any(keyword in document_content.lower() for keyword in ['结论', '总结', '结束'])
        
        structure_score = 0
        if has_introduction:
            structure_score += 0.3
        if has_body:
            structure_score += 0.4
        if has_conclusion:
            structure_score += 0.3
        
        return structure_score
    
    def calculate_accuracy_score(self, document_content, project_info):
        """
        计算准确性分数
        """
        accuracy_score = 0.0
        
        # 1. 事实准确性检查
        factual_accuracy = self.check_factual_accuracy(document_content, project_info)
        accuracy_score += factual_accuracy * 0.4
        
        # 2. 技术准确性检查
        technical_accuracy = self.check_technical_accuracy(document_content, project_info)
        accuracy_score += technical_accuracy * 0.4
        
        # 3. 语法和拼写检查
        grammar_accuracy = self.check_grammar_accuracy(document_content)
        accuracy_score += grammar_accuracy * 0.2
        
        return min(1.0, accuracy_score)
    
    def check_factual_accuracy(self, document_content, project_info):
        """
        检查事实准确性
        """
        # 使用LLM进行事实检查
        prompt = f"""
        请检查以下文档内容的事实准确性，特别是与项目信息相关的部分：
        
        项目信息：
        {project_info}
        
        文档内容：
        {document_content[:2000]}...
        
        请评估内容的事实准确性，返回0-1之间的分数，并指出可能的不准确之处。
        """
        
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "你是一个专业的事实检查员。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            
            response_text = response.choices[0].message.content.strip()
            
            # 简单解析响应中的分数
            import re
            score_match = re.search(r'(\d+\.?\d*)', response_text)
            if score_match:
                score = float(score_match.group(1))
                return min(1.0, score / 100) if score > 1 else score
        
        except Exception as e:
            print(f"事实检查失败: {e}")
        
        return 0.8  # 默认分数
    
    def check_technical_accuracy(self, document_content, project_info):
        """
        检查技术准确性
        """
        tech_stack = project_info.get('tech_stack', {})
        
        # 检查技术术语使用是否正确
        technical_terms = []
        technical_terms.extend(tech_stack.get('frontend_tech', []))
        technical_terms.extend(tech_stack.get('backend_tech', []))
        technical_terms.extend(tech_stack.get('database_tech', []))
        
        accuracy_score = 1.0
        
        for term in technical_terms:
            # 简单检查：技术术语是否在文档中正确使用
            if term in document_content:
                # 可以添加更复杂的检查逻辑
                pass
            else:
                # 如果技术栈中有某技术但文档中没有提及，可能是不完整的
                accuracy_score -= 0.1
        
        return max(0.0, accuracy_score)
    
    def check_grammar_accuracy(self, document_content):
        """
        检查语法准确性
        """
        # 简单的语法检查
        # 实际实现可以使用专门的语法检查工具
        
        # 检查常见语法错误
        grammar_issues = 0
        
        # 检查重复词
        words = document_content.split()
        for i in range(len(words) - 1):
            if words[i] == words[i + 1] and len(words[i]) > 2:
                grammar_issues += 1
        
        # 检查句子长度
        sentences = document_content.split('。')
        for sentence in sentences:
            if len(sentence) > 200:  # 句子过长
                grammar_issues += 1
        
        # 计算语法分数
        total_words = len(words)
        if total_words > 0:
            error_rate = grammar_issues / total_words
            grammar_score = max(0.0, 1.0 - error_rate * 10)
        else:
            grammar_score = 1.0
        
        return grammar_score
    
    def calculate_clarity_score(self, document_content):
        """
        计算清晰度分数
        """
        clarity_score = 0.0
        
        # 1. 语言清晰度
        language_clarity = self.assess_language_clarity(document_content)
        clarity_score += language_clarity * 0.4
        
        # 2. 结构清晰度
        structure_clarity = self.assess_structure_clarity(document_content)
        clarity_score += structure_clarity * 0.3
        
        # 3. 逻辑清晰度
        logic_clarity = self.assess_logic_clarity(document_content)
        clarity_score += logic_clarity * 0.3
        
        return min(1.0, clarity_score)
    
    def assess_language_clarity(self, document_content):
        """
        评估语言清晰度
        """
        # 简单的语言清晰度评估
        
        # 1. 平均句子长度
        sentences = [s.strip() for s in document_content.split('。') if s.strip()]
        if sentences:
            avg_sentence_length = sum(len(s) for s in sentences) / len(sentences)
            # 理想句子长度在30-60字之间
            if 30 <= avg_sentence_length <= 60:
                length_score = 1.0
            elif avg_sentence_length < 30:
                length_score = 0.8
            else:
                length_score = max(0.0, 1.0 - (avg_sentence_length - 60) / 100)
        else:
            length_score = 0.0
        
        # 2. 复杂词汇比例
        words = document_content.split()
        complex_words = [w for w in words if len(w) > 6]
        complex_ratio = len(complex_words) / len(words) if words else 0
        
        # 复杂词汇比例适中（10%-20%）
        if 0.1 <= complex_ratio <= 0.2:
            complexity_score = 1.0
        elif complex_ratio < 0.1:
            complexity_score = 0.8
        else:
            complexity_score = max(0.0, 1.0 - (complex_ratio - 0.2) * 2)
        
        return (length_score + complexity_score) / 2
    
    def assess_structure_clarity(self, document_content):
        """
        评估结构清晰度
        """
        # 检查文档结构标记
        structure_indicators = [
            '第一章', '第二章', '第三章',  # 章节标记
            '1.', '2.', '3.',  # 编号列表
            '首先', '其次', '最后',  # 顺序词
            '总之', '综上所述', '因此'  # 总结词
        ]
        
        found_indicators = sum(1 for indicator in structure_indicators if indicator in document_content)
        structure_score = min(1.0, found_indicators / len(structure_indicators) * 2)
        
        return structure_score
    
    def assess_logic_clarity(self, document_content):
        """
        评估逻辑清晰度
        """
        # 使用LLM评估逻辑清晰度
        prompt = f"""
        请评估以下文档内容的逻辑清晰度，返回0-1之间的分数：
        
        文档内容：
        {document_content[:1500]}...
        
        评估标准：
        - 论点是否清晰
        - 论据是否充分
        - 逻辑是否连贯
        - 结论是否合理
        """
        
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "你是一个专业的文档评估员。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            response_text = response.choices[0].message.content.strip()
            
            # 解析分数
            import re
            score_match = re.search(r'(\d+\.?\d*)', response_text)
            if score_match:
                score = float(score_match.group(1))
                return min(1.0, score / 100) if score > 1 else score
        
        except Exception as e:
            print(f"逻辑清晰度评估失败: {e}")
        
        return 0.7  # 默认分数
    
    def calculate_relevance_score(self, document_content, project_info):
        """
        计算相关性分数
        """
        relevance_score = 0.0
        
        # 1. 项目相关性
        project_relevance = self.assess_project_relevance(document_content, project_info)
        relevance_score += project_relevance * 0.5
        
        # 2. 领域相关性
        domain_relevance = self.assess_domain_relevance(document_content, project_info)
        relevance_score += domain_relevance * 0.3
        
        # 3. 目标相关性
        objective_relevance = self.assess_objective_relevance(document_content, project_info)
        relevance_score += objective_relevance * 0.2
        
        return min(1.0, relevance_score)
    
    def assess_project_relevance(self, document_content, project_info):
        """
        评估项目相关性
        """
        project_name = project_info.get('basic_info', {}).get('project_name', '')
        project_type = project_info.get('basic_info', {}).get('project_type', '')
        
        relevance_score = 0.0
        
        # 检查项目名称
        if project_name and project_name in document_content:
            relevance_score += 0.4
        
        # 检查项目类型关键词
        type_keywords = {
            '软件开发': ['开发', '软件', '系统', '应用'],
            '移动应用': ['移动', 'APP', '手机', '应用'],
            '数据分析': ['数据', '分析', '统计', '挖掘'],
            '人工智能': ['AI', '人工智能', '机器学习', '算法']
        }
        
        keywords = type_keywords.get(project_type, [])
        keyword_matches = sum(1 for keyword in keywords if keyword in document_content)
        
        if keywords:
            relevance_score += (keyword_matches / len(keywords)) * 0.6
        
        return min(1.0, relevance_score)
    
    def assess_domain_relevance(self, document_content, project_info):
        """
        评估领域相关性
        """
        tech_stack = project_info.get('tech_stack', {})
        
        # 收集技术关键词
        tech_keywords = []
        tech_keywords.extend(tech_stack.get('frontend_tech', []))
        tech_keywords.extend(tech_stack.get('backend_tech', []))
        tech_keywords.extend(tech_stack.get('database_tech', []))
        
        # 计算技术关键词匹配度
        if tech_keywords:
            matches = sum(1 for keyword in tech_keywords if keyword in document_content)
            relevance_score = matches / len(tech_keywords)
        else:
            relevance_score = 0.5  # 默认分数
        
        return relevance_score
    
    def assess_objective_relevance(self, document_content, project_info):
        """
        评估目标相关性
        """
        project_description = project_info.get('basic_info', {}).get('project_description', '')
        
        if not project_description:
            return 0.5  # 默认分数
        
        # 提取项目描述中的关键词
        description_words = project_description.split()
        
        # 计算关键词在文档中的出现频率
        matches = sum(1 for word in description_words if len(word) > 3 and word in document_content)
        
        if description_words:
            relevance_score = min(1.0, matches / len(description_words) * 2)
        else:
            relevance_score = 0.5
        
        return relevance_score
    
    def calculate_consistency_score(self, document_content):
        """
        计算一致性分数
        """
        consistency_score = 0.0
        
        # 1. 术语一致性
        terminology_consistency = self.check_terminology_consistency(document_content)
        consistency_score += terminology_consistency * 0.4
        
        # 2. 格式一致性
        format_consistency = self.check_format_consistency(document_content)
        consistency_score += format_consistency * 0.3
        
        # 3. 风格一致性
        style_consistency = self.check_style_consistency(document_content)
        consistency_score += style_consistency * 0.3
        
        return min(1.0, consistency_score)
    
    def check_terminology_consistency(self, document_content):
        """
        检查术语一致性
        """
        # 简单的术语一致性检查
        # 实际实现可以构建术语词典
        
        # 检查常见术语变体
        term_variants = {
            '用户界面': ['UI', '用户界面', '界面'],
            '应用程序': ['APP', '应用程序', '应用'],
            '数据库': ['DB', '数据库', '资料库'],
            '应用程序接口': ['API', '应用程序接口', '接口']
        }
        
        consistency_issues = 0
        
        for standard_term, variants in term_variants.items():
            used_variants = [v for v in variants if v in document_content]
            if len(used_variants) > 1:
                consistency_issues += 1
        
        # 计算一致性分数
        total_terms = len(term_variants)
        if total_terms > 0:
            consistency_score = 1.0 - (consistency_issues / total_terms)
        else:
            consistency_score = 1.0
        
        return max(0.0, consistency_score)
    
    def check_format_consistency(self, document_content):
        """
        检查格式一致性
        """
        # 简单的格式一致性检查
        # 检查标题格式、列表格式等
        
        # 检查标题格式一致性
        heading_patterns = [
            r'^\d+\.',  # 数字开头
            r'^第[一二三四五六七八九十]+章',  # 中文章节
            r'^[一二三四五六七八九十]+、',  # 中文编号
        ]
        
        import re
        lines = document_content.split('\n')
        headings = [line.strip() for line in lines if any(re.match(pattern, line.strip()) for pattern in heading_patterns)]
        
        if len(headings) < 2:
            return 1.0  # 标题太少，认为一致
        
        # 检查标题格式是否一致
        first_pattern = None
        consistency_issues = 0
        
        for heading in headings:
            matched_pattern = None
            for pattern in heading_patterns:
                if re.match(pattern, heading):
                    matched_pattern = pattern
                    break
            
            if first_pattern is None:
                first_pattern = matched_pattern
            elif matched_pattern != first_pattern:
                consistency_issues += 1
        
        if len(headings) > 0:
            consistency_score = 1.0 - (consistency_issues / len(headings))
        else:
            consistency_score = 1.0
        
        return max(0.0, consistency_score)
    
    def check_style_consistency(self, document_content):
        """
        检查风格一致性
        """
        # 简单的风格一致性检查
        # 检查语言风格、人称使用等
        
        # 检查人称一致性
        first_person_count = document_content.count('我') + document_content.count('我们')
        third_person_count = document_content.count('系统') + document_content.count('用户')
        
        total_person_references = first_person_count + third_person_count
        
        if total_person_references > 0:
            first_person_ratio = first_person_count / total_person_references
            # 如果第一人称和第三人称使用比例相当，认为不一致
            if 0.3 < first_person_ratio < 0.7:
                style_score = 0.7
            else:
                style_score = 1.0
        else:
            style_score = 1.0
        
        return style_score
    
    def calculate_overall_score(self, metric_scores):
        """
        计算总体分数
        """
        total_score = 0.0
        total_weight = 0.0
        
        for metric_name, metric_info in metric_scores.items():
            score = metric_info['score']
            weight = metric_info['weight']
            
            total_score += score * weight
            total_weight += weight
        
        if total_weight > 0:
            return total_score / total_weight
        else:
            return 0.0
    
    def identify_issues_and_suggestions(self, metric_scores, document_content):
        """
        识别问题和建议
        """
        issues = []
        suggestions = []
        
        for metric_name, metric_info in metric_scores.items():
            score = metric_info['score']
            threshold = metric_info['threshold']
            description = metric_info['description']
            
            if score < threshold:
                issues.append({
                    'metric': metric_name,
                    'description': description,
                    'score': score,
                    'threshold': threshold,
                    'severity': self.assess_issue_severity(score, threshold)
                })
                
                # 生成相应建议
                suggestion = self.generate_suggestion(metric_name, score, document_content)
                if suggestion:
                    suggestions.append(suggestion)
        
        return {
            'issues': issues,
            'suggestions': suggestions
        }
    
    def assess_issue_severity(self, score, threshold):
        """
        评估问题严重程度
        """
        gap = threshold - score
        
        if gap >= 0.3:
            return 'high'
        elif gap >= 0.15:
            return 'medium'
        else:
            return 'low'
    
    def generate_suggestion(self, metric_name, score, document_content):
        """
        生成改进建议
        """
        suggestions = {
            'completeness': [
                '添加更多详细信息，确保内容完整',
                '检查是否遗漏了重要章节或部分',
                '参考模板要求，补充缺失内容'
            ],
            'accuracy': [
                '核实技术术语和概念的使用',
                '检查数据和事实的准确性',
                '进行语法和拼写检查'
            ],
            'clarity': [
                '简化复杂句子，提高可读性',
                '使用更清晰的结构和标题',
                '避免使用过于专业的术语'
            ],
            'relevance': [
                '增加与项目相关的内容',
                '确保内容与项目目标一致',
                '添加更多领域相关的信息'
            ],
            'consistency': [
                '统一术语和表达方式',
                '保持格式和风格的一致性',
                '检查文档各部分的连贯性'
            ]
        }
        
        metric_suggestions = suggestions.get(metric_name, [])
        
        # 根据分数选择最相关的建议
        if metric_suggestions:
            if score < 0.5:
                return metric_suggestions[0]  # 最严重的建议
            elif score < 0.7:
                return metric_suggestions[1] if len(metric_suggestions) > 1 else metric_suggestions[0]
            else:
                return metric_suggestions[-1]  # 最轻微的建议
        
        return None
    
    def perform_detailed_analysis(self, document_content, project_info):
        """
        执行详细分析
        """
        detailed_analysis = {
            'content_statistics': self.calculate_content_statistics(document_content),
            'readability_metrics': self.calculate_readability_metrics(document_content),
            'technical_analysis': self.perform_technical_analysis(document_content, project_info),
            'improvement_priorities': self.identify_improvement_priorities(document_content, project_info)
        }
        
        return detailed_analysis
    
    def calculate_content_statistics(self, document_content):
        """
        计算内容统计
        """
        words = document_content.split()
        sentences = [s.strip() for s in document_content.split('。') if s.strip()]
        paragraphs = [p.strip() for p in document_content.split('\n\n') if p.strip()]
        
        return {
            'word_count': len(words),
            'sentence_count': len(sentences),
            'paragraph_count': len(paragraphs),
            'avg_words_per_sentence': len(words) / len(sentences) if sentences else 0,
            'avg_sentences_per_paragraph': len(sentences) / len(paragraphs) if paragraphs else 0
        }
    
    def calculate_readability_metrics(self, document_content):
        """
        计算可读性指标
        """
        words = document_content.split()
        sentences = [s.strip() for s in document_content.split('。') if s.strip()]
        
        if not sentences:
            return {'flesch_score': 0, 'reading_level': 'Unknown'}
        
        # 简化的Flesch可读性分数计算
        avg_sentence_length = len(words) / len(sentences)
        
        # 计算音节数（简化版）
        def count_syllables(word):
            vowels = 'aeiouAEIOU'
            syllable_count = 0
            prev_char_was_vowel = False
            
            for char in word:
                is_vowel = char in vowels
                if is_vowel and not prev_char_was_vowel:
                    syllable_count += 1
                prev_char_was_vowel = is_vowel
            
            return max(1, syllable_count)
        
        total_syllables = sum(count_syllables(word) for word in words)
        avg_syllables_per_word = total_syllables / len(words) if words else 0
        
        # Flesch Reading Ease Score
        flesch_score = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
        
        # 确定阅读级别
        if flesch_score >= 90:
            reading_level = '非常容易'
        elif flesch_score >= 80:
            reading_level = '容易'
        elif flesch_score >= 70:
            reading_level = '较容易'
        elif flesch_score >= 60:
            reading_level = '标准'
        elif flesch_score >= 50:
            reading_level = '较难'
        elif flesch_score >= 30:
            reading_level = '困难'
        else:
            reading_level = '非常困难'
        
        return {
            'flesch_score': round(flesch_score, 1),
            'reading_level': reading_level,
            'avg_sentence_length': round(avg_sentence_length, 1),
            'avg_syllables_per_word': round(avg_syllables_per_word, 1)
        }
    
    def perform_technical_analysis(self, document_content, project_info):
        """
        执行技术分析
        """
        tech_stack = project_info.get('tech_stack', {})
        
        # 提取文档中的技术术语
        technical_terms = []
        technical_terms.extend(tech_stack.get('frontend_tech', []))
        technical_terms.extend(tech_stack.get('backend_tech', []))
        technical_terms.extend(tech_stack.get('database_tech', []))
        
        # 统计技术术语出现频率
        term_frequency = {}
        for term in technical_terms:
            count = document_content.count(term)
            if count > 0:
                term_frequency[term] = count
        
        # 分析技术深度
        technical_depth = self.assess_technical_depth(document_content, technical_terms)
        
        return {
            'mentioned_technologies': list(term_frequency.keys()),
            'term_frequency': term_frequency,
            'technical_depth': technical_depth,
            'technology_coverage': len(term_frequency) / len(technical_terms) if technical_terms else 0
        }
    
    def assess_technical_depth(self, document_content, technical_terms):
        """
        评估技术深度
        """
        # 简单的技术深度评估
        depth_indicators = [
            '实现', '原理', '机制', '算法', '架构', '设计',
            '优化', '性能', '安全', '测试', '部署', '维护'
        ]
        
        indicator_count = sum(1 for indicator in depth_indicators if indicator in document_content)
        tech_term_count = sum(1 for term in technical_terms if term in document_content)
        
        if tech_term_count == 0:
            return 0.0
        
        # 技术深度 = (技术术语数量 + 深度指标数量) / (技术术语数量 * 2)
        depth_score = (tech_term_count + indicator_count) / (tech_term_count * 2)
        
        return min(1.0, depth_score)
    
    def identify_improvement_priorities(self, document_content, project_info):
        """
        识别改进优先级
        """
        priorities = []
        
        # 基于内容长度确定优先级
        content_length = len(document_content)
        if content_length < 500:
            priorities.append({
                'area': '内容完整性',
                'priority': 'high',
                'reason': '文档内容过短，需要扩充',
                'suggestion': '添加更多详细信息和说明'
            })
        
        # 基于技术覆盖度确定优先级
        tech_stack = project_info.get('tech_stack', {})
        all_tech = []
        all_tech.extend(tech_stack.get('frontend_tech', []))
        all_tech.extend(tech_stack.get('backend_tech', []))
        all_tech.extend(tech_stack.get('database_tech', []))
        
        mentioned_tech = [tech for tech in all_tech if tech in document_content]
        tech_coverage = len(mentioned_tech) / len(all_tech) if all_tech else 0
        
        if tech_coverage < 0.5:
            priorities.append({
                'area': '技术覆盖度',
                'priority': 'medium',
                'reason': f'技术覆盖度仅为{tech_coverage:.1%}，需要增加技术相关内容',
                'suggestion': '添加更多关于项目技术栈的说明和实现细节'
            })
        
        # 基于可读性确定优先级
        readability = self.calculate_readability_metrics(document_content)
        if readability['flesch_score'] < 50:
            priorities.append({
                'area': '可读性',
                'priority': 'medium',
                'reason': f'文档可读性较差（{readability["reading_level"]}）',
                'suggestion': '简化句子结构，使用更清晰的表达'
            })
        
        return priorities
```

### 7.4 质量报告生成

#### 7.4.1 质量报告生成器

```python
class QualityReportGenerator:
    def __init__(self):
        self.template_engine = TemplateEngine()
        self.visualization_engine = VisualizationEngine()
        self.export_service = ExportService()
    
    def generate_quality_report(self, validation_result, format_check_result, document_info):
        """
        生成质量报告
        """
        report_data = {
            'document_info': document_info,
            'validation_result': validation_result,
            'format_check_result': format_check_result,
            'overall_assessment': self.calculate_overall_assessment(validation_result, format_check_result),
            'recommendations': self.generate_recommendations(validation_result, format_check_result),
            'generated_at': datetime.now().isoformat()
        }
        
        # 生成不同格式的报告
        report_formats = {
            'html': self.generate_html_report(report_data),
            'pdf': self.generate_pdf_report(report_data),
            'json': self.generate_json_report(report_data),
            'summary': self.generate_summary_report(report_data)
        }
        
        return report_formats
    
    def calculate_overall_assessment(self, validation_result, format_check_result):
        """
        计算总体评估
        """
        content_score = validation_result.get('overall_score', 0)
        format_score = format_check_result.get('overall_score', 0)
        
        # 加权计算总体分数
        overall_score = (content_score * 0.6) + (format_score * 0.4)
        
        # 确定等级
        if overall_score >= 0.9:
            grade = '优秀'
        elif overall_score >= 0.8:
            grade = '良好'
        elif overall_score >= 0.7:
            grade = '中等'
        elif overall_score >= 0.6:
            grade = '及格'
        else:
            grade = '不及格'
        
        return {
            'overall_score': round(overall_score, 2),
            'grade': grade,
            'content_score': round(content_score, 2),
            'format_score': round(format_score, 2),
            'assessment_summary': self.generate_assessment_summary(overall_score)
        }
    
    def generate_assessment_summary(self, overall_score):
        """
        生成评估摘要
        """
        if overall_score >= 0.9:
            return "文档质量优秀，内容完整、准确、清晰，格式规范，可以直接使用。"
        elif overall_score >= 0.8:
            return "文档质量良好，基本满足要求，有少量需要改进的地方。"
        elif overall_score >= 0.7:
            return "文档质量中等，存在一些问题，建议进行修改和完善。"
        elif overall_score >= 0.6:
            return "文档质量及格，但存在较多问题，需要大幅修改。"
        else:
            return "文档质量不合格，需要重新编写或大幅修改。"
    
    def generate_recommendations(self, validation_result, format_check_result):
        """
        生成改进建议
        """
        recommendations = []
        
        # 基于内容验证结果的建议
        content_suggestions = validation_result.get('suggestions', [])
        for suggestion in content_suggestions:
            recommendations.append({
                'category': '内容质量',
                'priority': 'medium',
                'suggestion': suggestion
            })
        
        # 基于格式检查结果的建议
        format_issues = format_check_result.get('document_structure', {}).get('issues', [])
        for issue in format_issues:
            recommendations.append({
                'category': '格式规范',
                'priority': issue.get('severity', 'medium'),
                'suggestion': issue.get('suggestion', '')
            })
        
        # 按优先级排序
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        recommendations.sort(key=lambda x: priority_order.get(x.get('priority', 'low'), 0), reverse=True)
        
        return recommendations[:10]  # 返回前10个最重要的建议
    
    def generate_html_report(self, report_data):
        """
        生成HTML格式报告
        """
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>文档质量报告</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
                .section { margin: 20px 0; }
                .score-circle { width: 100px; height: 100px; border-radius: 50%; display: inline-block; text-align: center; line-height: 100px; font-size: 24px; font-weight: bold; color: white; }
                .excellent { background-color: #4CAF50; }
                .good { background-color: #2196F3; }
                .average { background-color: #FF9800; }
                .pass { background-color: #9C27B0; }
                .fail { background-color: #F44336; }
                .metric { margin: 10px 0; padding: 10px; border-left: 4px solid #2196F3; background-color: #f9f9f9; }
                .issue { margin: 10px 0; padding: 10px; border-left: 4px solid #F44336; background-color: #ffebee; }
                .recommendation { margin: 10px 0; padding: 10px; border-left: 4px solid #4CAF50; background-color: #e8f5e8; }
                table { width: 100%; border-collapse: collapse; margin: 10px 0; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>文档质量报告</h1>
                <p>文档名称: {{document_info.name}}</p>
                <p>生成时间: {{generated_at}}</p>
            </div>
            
            <div class="section">
                <h2>总体评估</h2>
                <div class="score-circle {{grade_class}}">{{overall_assessment.grade}}</div>
                <p>总体分数: {{overall_assessment.overall_score}}</p>
                <p>内容分数: {{overall_assessment.content_score}}</p>
                <p>格式分数: {{overall_assessment.format_score}}</p>
                <p>{{overall_assessment.assessment_summary}}</p>
            </div>
            
            <div class="section">
                <h2>内容质量指标</h2>
                {% for metric, data in validation_result.metric_scores.items() %}
                <div class="metric">
                    <h3>{{data.description}}</h3>
                    <p>分数: {{data.score}} (权重: {{data.weight}})</p>
                    <p>阈值: {{data.threshold}}</p>
                    <p>状态: {{"通过" if data.passed else "未通过"}}</p>
                </div>
                {% endfor %}
            </div>
            
            <div class="section">
                <h2>格式检查结果</h2>
                {% for check_type, result in format_check_result.items() %}
                {% if result.issues %}
                <div class="issue">
                    <h3>{{check_type}} 问题</h3>
                    {% for issue in result.issues %}
                    <p>{{issue.message}}</p>
                    <p>建议: {{issue.suggestion}}</p>
                    {% endfor %}
                </div>
                {% endif %}
                {% endfor %}
            </div>
            
            <div class="section">
                <h2>改进建议</h2>
                {% for rec in recommendations %}
                <div class="recommendation">
                    <p><strong>{{rec.category}}</strong> (优先级: {{rec.priority}})</p>
                    <p>{{rec.suggestion}}</p>
                </div>
                {% endfor %}
            </div>
        </body>
        </html>
        """
        
        # 渲染模板
        grade_class_map = {
            '优秀': 'excellent',
            '良好': 'good',
            '中等': 'average',
            '及格': 'pass',
            '不及格': 'fail'
        }
        
        template_data = report_data.copy()
        template_data['grade_class'] = grade_class_map.get(report_data['overall_assessment']['grade'], 'fail')
        
        return self.template_engine.render(html_template, template_data)
    
    def generate_pdf_report(self, report_data):
        """
        生成PDF格式报告
        """
        # 使用HTML转PDF
        html_content = self.generate_html_report(report_data)
        
        # 转换为PDF
        pdf_content = self.convert_html_to_pdf(html_content)
        
        return pdf_content
    
    def convert_html_to_pdf(self, html_content):
        """
        将HTML转换为PDF
        """
        # 使用weasyprint或其他HTML到PDF转换库
        try:
            import weasyprint
            pdf_content = weasyprint.HTML(string=html_content).write_pdf()
            return pdf_content
        except ImportError:
            # 如果没有安装weasyprint，返回错误信息
            return b"Error: weasyprint not installed. Please install it to generate PDF reports."
    
    def generate_json_report(self, report_data):
        """
        生成JSON格式报告
        """
        import json
        
        return json.dumps(report_data, ensure_ascii=False, indent=2)
    
    def generate_summary_report(self, report_data):
        """
        生成摘要报告
        """
        summary = {
            'document_name': report_data['document_info'].get('name', 'Unknown'),
            'overall_grade': report_data['overall_assessment']['grade'],
            'overall_score': report_data['overall_assessment']['overall_score'],
            'key_issues': [],
            'top_recommendations': [],
            'generated_at': report_data['generated_at']
        }
        
        # 提取关键问题
        validation_result = report_data['validation_result']
        for metric, data in validation_result['metric_scores'].items():
            if not data['passed']:
                summary['key_issues'].append({
                    'metric': data['description'],
                    'score': data['score'],
                    'threshold': data['threshold']
                })
        
        # 提取前3个建议
        summary['top_recommendations'] = report_data['recommendations'][:3]
        
        return summary
```

通过以上设计和实现，Lumoscribe AI系统建立了完整的质量控制与保证体系，包括项目信息管理和文档质量检查两大核心功能。项目信息管理提供了完整的项目信息输入、验证、存储和上下文构建机制，而质量控制则从格式和内容两个维度确保生成文档的质量。这些功能共同保证了系统输出文档的专业性和可靠性。
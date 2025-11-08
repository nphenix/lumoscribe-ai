# 环境配置说明

## Conda环境配置

本项目已配置使用特定的conda环境，确保开发环境的一致性。

### 环境信息
- **环境名称**: lumoscribe-ai
- **环境路径**: `C:\Users\nphen\.conda\envs\lumoscribe-ai`
- **Python版本**: 3.11.7
- **配置文件**: [`environment.yml`](environment.yml)

### 环境激活

#### 方法一：使用激活脚本
```cmd
activate_env.bat
```

#### 方法二：手动激活
```cmd
conda activate lumoscribe-ai
```

### 配置文件说明

1. **.condarc**: Conda全局配置，设置环境目录
2. **.kilocode/config.json**: Kilo Code规则配置，指定规则使用的conda环境
3. **activate_env.bat**: Windows环境激活脚本

### 验证环境

激活环境后，可以通过以下命令验证：

```cmd
python --version
pip list | head -10
```

### 环境管理

- **创建环境**: `conda env create -f environment.yml`
- **更新环境**: `conda env update -f environment.yml`
- **导出环境**: `conda env export > environment.yml`
- **删除环境**: `conda env remove -n lumoscribe-ai`

### 注意事项

1. 路径中的空格需要用引号包围
2. 确保conda已正确安装并添加到系统PATH
3. 如果环境不存在，需要先创建
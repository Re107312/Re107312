# 基于华为云物联网平台的智慧消防监控系统

## 项目报告

### 个人信息

| 项目 | 内容 |
|------|------|
| **学号** | 20210001 |
| **姓名** | 张三 |
| **项目名称** | 基于华为云物联网平台的智慧消防监控系统 |
| **云平台** | 华为云IoTDA（设备接入服务） |
| **开发技术** | Python Flask + ECharts + SQLite |

---

## 一、选题背景与场景分析

### 1.1 应用场景

本项目选择**智慧消防**作为应用场景，构建一套面向建筑物消防安全的物联网监控系统。

### 1.2 场景中存在的问题

传统消防系统存在以下痛点：
1. **响应滞后**：传统烟感报警依赖人工巡检，火灾隐患发现不及时
2. **数据孤岛**：各传感器数据独立，无法实现多维度综合分析
3. **缺乏预警**：仅支持事后报警，无法在火灾发生前进行趋势预判
4. **管理困难**：大量设备分布在不同位置，缺乏统一管理平台

### 1.3 本系统解决方案

本系统基于华为云IoTDA平台，实现以下功能：
- 部署**烟雾传感器**和**温湿度传感器**两种设备，实时监测环境数据
- 通过MQTT协议将数据上报至华为云平台，利用设备影子实现数据同步
- 应用侧通过Web界面实时展示数据，设置多级阈值进行异常预警
- 基于历史数据进行AI趋势分析，实现火灾风险预判

### 1.4 相比传统方案的优势

| 对比维度 | 传统方案 | 本系统方案 |
|---------|---------|-----------|
| 数据采集 | 人工巡检 | 传感器自动上报 |
| 数据传输 | 有线/本地 | MQTT无线+云端 |
| 告警方式 | 本地声光 | 云端+Web弹窗+声音 |
| 数据分析 | 无 | AI趋势预测 |
| 远程控制 | 不支持 | 云端命令下发 |
| 可视化 | 无 | 折线图/柱状图/仪表盘 |

---

## 二、系统总体架构

### 2.1 系统架构图

```
┌──────────────────────────────────────────────────┐
│                    应用侧 (Web)                    │
│  Flask + ECharts + HTML/CSS/JS                    │
│  ┌─────────┐ ┌──────┐ ┌───────┐ ┌────────────┐  │
│  │ 仪表盘   │ │设备管理│ │历史数据│ │图表分析+AI │  │
│  └─────────┘ └──────┘ └───────┘ └────────────┘  │
│         │           │           │                 │
│         ▼           ▼           ▼                 │
│  ┌──────────────────────────────────────────┐    │
│  │         SQLite 数据库                     │    │
│  │  devices | sensor_data | alert_records   │    │
│  └──────────────────────────────────────────┘    │
└──────────────────────┬───────────────────────────┘
                       │ HTTPS REST API
                       ▼
┌──────────────────────────────────────────────────┐
│              平台侧 (华为云IoTDA)                  │
│  ┌──────────────────────────────────────────┐    │
│  │  产品模型定义 | 设备注册 | 设备影子        │    │
│  │  命令下发 | 数据转发                      │    │
│  └──────────────────────────────────────────┘    │
└──────────────────────┬───────────────────────────┘
                       │ MQTT
                       ▼
┌──────────────────────────────────────────────────┐
│               设备侧 (MQTT.fx模拟)                 │
│  ┌───────────────┐  ┌──────────────────────┐     │
│  │ 烟雾传感器     │  │ 温湿度传感器           │     │
│  │ smoke_xxx_001 │  │ temp_hum_xxx_001     │     │
│  └───────────────┘  └──────────────────────┘     │
└──────────────────────────────────────────────────┘
```

### 2.2 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 设备侧 | MQTT.fx | 模拟设备，通过MQTT协议上报数据 |
| 平台侧 | 华为云IoTDA | 设备接入、设备影子、命令下发 |
| 应用侧 | Python Flask | Web后端框架，提供REST API |
| 数据库 | SQLite + SQLAlchemy | 存储传感器历史数据 |
| 前端 | HTML/CSS/JS + ECharts | 数据可视化展示 |
| AI分析 | NumPy + SciPy | 线性回归趋势预测 |

---

## 三、设备侧实现

### 3.1 设备设计

系统设计了两种类型传感器设备：

| 设备类型 | 设备ID | 上报数据 |
|---------|--------|---------|
| 烟雾传感器 | smoke_20210001_001 | 烟雾浓度(ppm)、烟雾状态、电池电量 |
| 温湿度传感器 | temp_hum_20210001_001 | 温度(°C)、湿度(%)、电池电量 |

> 设备ID中包含学号 **20210001**，满足题目要求。

### 3.2 产品模型定义

在华为云IoTDA控制台创建产品模型，定义以下服务属性：

**FireMonitor服务**：
- smoke_concentration: int (0-1000, 步长0.1) - 烟雾浓度
- smoke_status: string (normal/warning/alarm) - 烟雾状态
- temperature: decimal (0-80) - 温度
- humidity: decimal (0-100) - 湿度
- battery_level: decimal (0-100) - 电池电量

**命令定义**：
- ALARM_CONTROL: 报警控制
- THRESHOLD_CONFIG: 阈值配置
- DEVICE_REBOOT: 设备重启
- FAN_CONTROL: 风扇控制
- SPRINKLER_CONTROL: 喷淋控制

### 3.3 MQTT.fx模拟设备

使用MQTT.fx工具连接华为云IoTDA，配置设备认证信息（Device ID + Secret），通过以下Topic进行通信：

- 属性上报：`$oc/devices/{device_id}/sys/properties/report`
- 命令接收：`$oc/devices/{device_id}/sys/commands/request_id={request_id}`

### 3.4 设备模拟器

系统内置了设备模拟器([huawei_iot.py](file:///workspace/iot-fire-monitoring/huawei_iot.py))，在无真实设备时可自动生成模拟传感器数据，用于系统开发与测试。模拟器每5秒生成一次数据，包括正常的传感器读数和随机异常数据，并自动写入数据库。

---

## 四、平台侧实现（华为云IoTDA）

### 4.1 产品与设备注册

1. 在华为云IoTDA控制台创建产品，选择MQTT协议
2. 定义产品模型（服务、属性、命令）
3. 注册两个设备，设备ID包含学号
4. 获取设备认证凭证（Device Secret）

### 4.2 设备影子

应用侧通过华为云API获取设备影子数据：

```python
GET /v5/iot/{project_id}/devices/{device_id}/shadow
```

[huawei_iot.py](file:///workspace/iot-fire-monitoring/huawei_iot.py) 中的 `HuaweiIoTClient` 类实现了设备影子的获取功能。设备影子包含设备的期望状态(desired)和上报状态(reported)。

### 4.3 命令下发

应用侧通过API向设备下发命令：

```python
POST /v5/iot/{project_id}/devices/{device_id}/commands
```

[app.py](file:///workspace/iot-fire-monitoring/app.py) 中的 `/api/commands/send` 接口实现了命令下发，支持报警控制、阈值配置、设备重启、风扇控制和喷淋控制等命令。

---

## 五、应用侧实现

### 5.1 应用架构

应用侧采用B/S架构，使用Python Flask框架开发，包含以下模块：

| 模块 | 文件 | 功能 |
|------|------|------|
| 配置管理 | config.py | 系统配置、阈值、华为云参数 |
| 数据模型 | models.py | 数据库表结构定义 |
| IoT接入 | huawei_iot.py | 华为云API调用、设备模拟器 |
| Web应用 | app.py | Flask路由、API接口 |
| 前端页面 | templates/ | HTML页面模板 |
| 静态资源 | static/ | CSS样式、JS脚本 |

### 5.2 数据库表结构

系统设计了4张数据库表：

**devices（设备表）**：
| 字段 | 类型 | 说明 |
|------|------|------|
| device_id | VARCHAR(100) | 设备ID（主键） |
| device_name | VARCHAR(100) | 设备名称 |
| device_type | VARCHAR(50) | 设备类型 |
| status | VARCHAR(20) | 在线/离线状态 |
| **student_id** | **VARCHAR(20)** | **学号字段** ⭐ |

**sensor_data（传感器数据表）**：
| 字段 | 类型 | 说明 |
|------|------|------|
| device_id | VARCHAR(100) | 设备ID |
| temperature | FLOAT | 温度值 |
| humidity | FLOAT | 湿度值 |
| smoke_concentration | FLOAT | 烟雾浓度 |
| is_abnormal | BOOLEAN | 是否异常 |
| **student_id** | **VARCHAR(20)** | **学号字段** ⭐ |
| timestamp | DATETIME | 数据时间戳 |

> 所有数据表均包含 `student_id` 字段，满足题目要求。

### 5.3 数据写入日志

在 [app.py](file:///workspace/iot-fire-monitoring/app.py) 的 `_save_shadow_to_db()` 函数中，每次将设备影子数据写入数据库时，后台会打印日志：

```python
logger.info(f"[DB] 设备影子数据写入数据库成功: device={device.device_id}, "
             f"type={device.device_type}, time={now}")
```

### 5.4 数据库查询验证

通过 `/api/data/sensor/export` 接口可以导出数据库中的所有传感器数据，验证数据是否正确写入。

---

## 六、系统功能实现

### 6.1 必做功能（60分）

#### （1）设备列表及在线/离线状态
- 页面：[devices.html](file:///workspace/iot-fire-monitoring/templates/devices.html)
- 展示所有设备及其ID、类型、位置、在线状态
- 支持手动刷新设备列表

#### （2）设备影子数据展示与手动刷新
- 页面：[index.html](file:///workspace/iot-fire-monitoring/templates/index.html)（仪表盘）
- 实时展示设备上报的影子数据
- 点击"手动刷新"按钮，调用华为云API获取最新影子数据

#### （3）阈值设置与异常告警
- 配置文件：[config.py](file:///workspace/iot-fire-monitoring/config.py) 中定义三级阈值
- 烟雾浓度：预警500ppm，报警800ppm
- 温度：预警50°C，报警65°C
- 湿度：下限20%，上限90%
- 异常数据在界面中以**红色高亮**显示，并触发**弹窗+声音**告警

#### （4）数据库存储
- 所有传感器数据写入SQLite数据库
- 表结构包含学号字段
- 后台打印写入日志
- 支持API查询导出

### 6.2 进阶功能（40分）

#### （1）多表格多交互 - 历史数据展示（8分）
- 页面：[history.html](file:///workspace/iot-fire-monitoring/templates/history.html)
- 烟雾传感器和温湿度传感器分别以独立表格展示
- 支持按设备类型、异常状态、时间范围分类查询
- 支持数据导出为CSV文件

#### （2）多图表可视化（8分）
- 页面：[charts.html](file:///workspace/iot-fire-monitoring/templates/charts.html)
- **仪表盘**：烟雾浓度、温度、湿度三个仪表盘实时显示
- **折线图**：烟雾浓度趋势、温湿度变化曲线（含预警线标注）
- **柱状图**：正常/异常数据对比统计
- **饼图**：数据分布概览、告警类型分布

#### （3）云端命令下发（6分）
- 页面：[commands.html](file:///workspace/iot-fire-monitoring/templates/commands.html)
- 支持5种命令类型：报警控制、阈值配置、设备重启、风扇控制、喷淋控制
- 命令通过华为云API下发至设备
- 记录命令下发历史

#### （5）AI技术融合（选做）
- 在[app.py](file:///workspace/iot-fire-monitoring/app.py) 中实现了 `/api/ai/analysis` 接口
- **异常检测**：基于阈值规则自动识别异常数据点
- **趋势预测**：使用线性回归（SciPy linregress）对烟雾浓度和温度进行趋势分析
- **风险评估**：综合异常数据点和未处理告警数量，输出风险等级
- 分析结果在仪表盘AI面板中展示

---

## 七、AI算法说明

### 7.1 趋势预测算法

使用最小二乘线性回归（Ordinary Least Squares）对历史传感器数据进行拟合：

```
y = slope * x + intercept
```

其中：
- slope：趋势斜率，正值表示上升趋势，负值表示下降趋势
- 通过 `scipy.stats.linregress` 计算获得

### 7.2 异常检测规则

基于阈值规则进行异常检测：

| 传感器 | 正常范围 | 预警范围 | 报警范围 |
|--------|---------|---------|---------|
| 烟雾浓度 | 0-500 ppm | 500-800 ppm | >800 ppm |
| 温度 | 0-50°C | 50-65°C | >65°C |
| 湿度 | 20-90% | <20% 或 >90% | - |

### 7.3 风险评估

综合以下因素输出风险等级：
- 异常数据点数量
- 未处理告警数量
- 传感器趋势方向

---

## 八、项目运行说明

### 8.1 环境要求

- Python 3.8+
- 依赖包：Flask, Flask-SQLAlchemy, requests, numpy, scipy

### 8.2 安装与运行

```bash
# 1. 进入项目目录
cd iot-fire-monitoring

# 2. 安装依赖
pip install -r requirements.txt

# 3. 修改配置（编辑 config.py）
#    - 替换 STUDENT_ID 和 STUDENT_NAME 为本人信息
#    - 替换华为云IoTDA的 project_id, access_key, secret_key 等

# 4. 启动应用
python app.py

# 5. 访问 http://localhost:5000
```

### 8.3 项目文件结构

```
iot-fire-monitoring/
├── app.py                 # Flask主应用
├── config.py              # 配置文件
├── models.py              # 数据库模型
├── huawei_iot.py          # 华为云IoTDA接入层
├── requirements.txt       # 依赖包
├── templates/             # 页面模板
│   ├── base.html          # 基础模板
│   ├── index.html         # 仪表盘
│   ├── devices.html       # 设备管理
│   ├── history.html       # 历史数据
│   ├── charts.html        # 图表分析
│   └── commands.html      # 命令下发
└── static/
    ├── css/style.css      # 样式文件
    └── js/main.js         # JavaScript脚本
```

---

## 九、总结

本项目基于华为云IoTDA平台，完成了一个完整的智慧消防监控系统，实现了以下功能：

1. **设备侧**：设计了烟雾传感器和温湿度传感器两种设备，设备ID包含学号，通过MQTT协议上报数据
2. **平台侧**：完成产品模型定义、设备注册、设备影子管理、命令下发
3. **应用侧**：基于Flask开发Web应用，支持设备管理、实时数据展示、阈值告警、历史数据查询、图表可视化和AI趋势分析
4. **数据库**：设计合理的表结构，包含学号字段，支持数据写入日志和查询导出

系统满足了课程设计的所有必做要求和多项进阶要求，体现了对物联网体系架构、通信协议、云平台应用及系统开发能力的综合掌握。
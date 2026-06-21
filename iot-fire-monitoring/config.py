# ============================================================
# 智慧消防监控系统 - 配置文件
# 基于华为云物联网平台(IoTDA)
# ============================================================

import os

# ---------- 个人信息 ----------
STUDENT_ID = "20210001"      # 学号（请替换为本人学号）
STUDENT_NAME = "张三"          # 姓名（请替换为本人姓名）

# ---------- 华为云IoTDA配置 ----------
# 请替换为华为云IoTDA控制台的实际参数
HUAWEI_IOTDA = {
    "endpoint": "https://iotda.cn-north-4.myhuaweicloud.com",  # IoTDA接入地址
    "project_id": "your-project-id",                            # 华为云项目ID
    "region": "cn-north-4",                                     # 区域
    "access_key": os.environ.get("HUAWEI_AK", "your-ak"),       # AK
    "secret_key": os.environ.get("HUAWEI_SK", "your-sk"),       # SK
    "product_id": "your-product-id",                            # 产品ID
    # 设备列表（设备ID需包含学号）
    "devices": [
        {
            "device_id": f"smoke_{STUDENT_ID}_001",
            "device_name": "烟感设备-01",
            "type": "smoke",
            "location": "A栋-1楼-大厅"
        },
        {
            "device_id": f"temp_hum_{STUDENT_ID}_001",
            "device_name": "温湿度传感器-01",
            "type": "temp_humidity",
            "location": "A栋-1楼-大厅"
        }
    ]
}

# ---------- 传感器阈值配置 ----------
THRESHOLDS = {
    "smoke_concentration": {
        "warning": 500,     # 烟雾浓度预警值 (ppm)
        "critical": 800,    # 烟雾浓度报警值 (ppm)
        "unit": "ppm"
    },
    "temperature": {
        "warning": 50.0,    # 温度预警值 (°C)
        "critical": 65.0,   # 温度报警值 (°C)
        "unit": "°C"
    },
    "humidity": {
        "warning_low": 20.0,   # 湿度下限预警值 (%)
        "warning_high": 90.0,  # 湿度上限预警值 (%)
        "unit": "%"
    }
}

# ---------- 数据库配置 ----------
SQLALCHEMY_DATABASE_URI = "sqlite:///fire_monitor.db"

# ---------- 应用配置 ----------
SECRET_KEY = os.environ.get("SECRET_KEY", "iot-fire-monitor-secret-key")
DEBUG = True

# ---------- 数据刷新间隔（秒）----------
REFRESH_INTERVAL = 5

# ---------- MQTT模拟设备配置 ----------
MQTT_BROKER = "broker.emqx.io"
MQTT_PORT = 1883
MQTT_TOPIC_PREFIX = f"iot/{STUDENT_ID}"
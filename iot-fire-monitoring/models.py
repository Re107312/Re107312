# ============================================================
# 智慧消防监控系统 - 数据库模型层
# 数据库表结构：设备表、传感器数据表、告警记录表、命令下发记录表
# ============================================================

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Device(db.Model):
    """设备信息表"""
    __tablename__ = "devices"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    device_name = db.Column(db.String(100), nullable=False)
    device_type = db.Column(db.String(50), nullable=False)  # smoke / temp_humidity
    location = db.Column(db.String(200))
    status = db.Column(db.String(20), default="offline")  # online / offline
    student_id = db.Column(db.String(20), nullable=False, default="20210001")
    last_online_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id,
            "device_name": self.device_name,
            "device_type": self.device_type,
            "location": self.location,
            "status": self.status,
            "student_id": self.student_id,
            "last_online_time": self.last_online_time.strftime("%Y-%m-%d %H:%M:%S") if self.last_online_time else None,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }


class SensorData(db.Model):
    """传感器数据表（存储历史数据）"""
    __tablename__ = "sensor_data"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(100), nullable=False, index=True)
    device_type = db.Column(db.String(50), nullable=False)
    student_id = db.Column(db.String(20), nullable=False, default="20210001")
    # 传感器数据字段
    temperature = db.Column(db.Float)          # 温度 (°C)
    humidity = db.Column(db.Float)             # 湿度 (%)
    smoke_concentration = db.Column(db.Float)  # 烟雾浓度 (ppm)
    # 状态字段
    smoke_status = db.Column(db.String(20))    # normal / warning / alarm
    battery_level = db.Column(db.Float)        # 电池电量 (%)
    timestamp = db.Column(db.DateTime, default=datetime.now, index=True)
    is_abnormal = db.Column(db.Boolean, default=False)  # 是否异常数据

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id,
            "device_type": self.device_type,
            "student_id": self.student_id,
            "temperature": self.temperature,
            "humidity": self.humidity,
            "smoke_concentration": self.smoke_concentration,
            "smoke_status": self.smoke_status,
            "battery_level": self.battery_level,
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S") if self.timestamp else None,
            "is_abnormal": self.is_abnormal
        }


class AlertRecord(db.Model):
    """告警记录表"""
    __tablename__ = "alert_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(100), nullable=False, index=True)
    device_name = db.Column(db.String(100))
    alert_type = db.Column(db.String(50), nullable=False)  # smoke / temperature / humidity
    alert_level = db.Column(db.String(20), nullable=False)  # warning / critical
    alert_value = db.Column(db.Float)
    threshold_value = db.Column(db.Float)
    alert_message = db.Column(db.String(500))
    student_id = db.Column(db.String(20), nullable=False, default="20210001")
    is_handled = db.Column(db.Boolean, default=False)
    handled_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id,
            "device_name": self.device_name,
            "alert_type": self.alert_type,
            "alert_level": self.alert_level,
            "alert_value": self.alert_value,
            "threshold_value": self.threshold_value,
            "alert_message": self.alert_message,
            "student_id": self.student_id,
            "is_handled": self.is_handled,
            "handled_time": self.handled_time.strftime("%Y-%m-%d %H:%M:%S") if self.handled_time else None,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }


class CommandRecord(db.Model):
    """命令下发记录表"""
    __tablename__ = "command_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(100), nullable=False)
    command_name = db.Column(db.String(100), nullable=False)
    command_params = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")  # pending / sent / success / failed
    student_id = db.Column(db.String(20), nullable=False, default="20210001")
    result_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    executed_at = db.Column(db.DateTime)

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id,
            "command_name": self.command_name,
            "command_params": self.command_params,
            "status": self.status,
            "student_id": self.student_id,
            "result_message": self.result_message,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "executed_at": self.executed_at.strftime("%Y-%m-%d %H:%M:%S") if self.executed_at else None
        }


def init_db(app):
    """初始化数据库并创建所有表"""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("[DB] 数据库表创建成功")
        # 初始化设备数据
        from config import HUAWEI_IOTDA, STUDENT_ID
        for dev_info in HUAWEI_IOTDA["devices"]:
            existing = Device.query.filter_by(device_id=dev_info["device_id"]).first()
            if not existing:
                device = Device(
                    device_id=dev_info["device_id"],
                    device_name=dev_info["device_name"],
                    device_type=dev_info["type"],
                    location=dev_info["location"],
                    student_id=STUDENT_ID,
                    status="offline"
                )
                db.session.add(device)
        db.session.commit()
        print("[DB] 设备数据初始化完成")
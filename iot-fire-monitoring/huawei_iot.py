# ============================================================
# 智慧消防监控系统 - 华为云IoTDA接入层
# 实现设备影子获取、设备管理、命令下发等功能
# 同时包含模拟设备数据生成器（用于开发测试）
# ============================================================

import hashlib
import hmac
import json
import time
import random
import threading
import requests
from datetime import datetime
from models import db, Device, SensorData, AlertRecord
from config import (
    HUAWEI_IOTDA, THRESHOLDS, STUDENT_ID, STUDENT_NAME
)


# ============================================================
# 华为云API签名认证（AK/SK签名）
# ============================================================
class HuaweiAuth:
    """华为云API AK/SK签名认证"""

    @staticmethod
    def sign_request(method, url, headers, body, ak, sk):
        """对请求进行签名"""
        # 简化签名实现，实际使用华为云SDK更可靠
        timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        headers["X-Sdk-Date"] = timestamp
        headers["host"] = url.split("//")[1].split("/")[0]

        # 构建CanonicalRequest
        canonical_uri = "/" + "/".join(url.split("//")[1].split("/")[1:])
        if not canonical_uri.endswith("/"):
            canonical_uri = canonical_uri.split("?")[0] if "?" in canonical_uri else canonical_uri

        # 构建签名
        signed_headers = "host;x-sdk-date"
        payload_hash = hashlib.sha256(body.encode("utf-8") if body else b"").hexdigest()

        canonical_request = f"{method}\n{canonical_uri}\n\n{signed_headers}\n{payload_hash}"

        # 构建StringToSign
        hashed_canonical = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = f"SDK-HMAC-SHA256\n{timestamp}\n{hashed_canonical}"

        # 计算签名
        signature = hmac.new(
            sk.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        authorization = (
            f"SDK-HMAC-SHA256 "
            f"Access={ak}, "
            f"SignedHeaders={signed_headers}, "
            f"Signature={signature}"
        )
        headers["Authorization"] = authorization
        return headers


# ============================================================
# 华为云IoTDA API客户端
# ============================================================
class HuaweiIoTClient:
    """华为云IoTDA设备接入服务客户端"""

    def __init__(self):
        self.endpoint = HUAWEI_IOTDA["endpoint"]
        self.project_id = HUAWEI_IOTDA["project_id"]
        self.ak = HUAWEI_IOTDA["access_key"]
        self.sk = HUAWEI_IOTDA["secret_key"]
        self.product_id = HUAWEI_IOTDA["product_id"]
        self._simulated_mode = True  # 开发模式：使用模拟数据

    def _request(self, method, path, body=None, params=None):
        """发送带签名的API请求"""
        url = f"{self.endpoint}/v5/iot/{self.project_id}{path}"
        headers = {"Content-Type": "application/json"}
        body_str = json.dumps(body) if body else ""

        try:
            headers = HuaweiAuth.sign_request(
                method, url, headers, body_str, self.ak, self.sk
            )
            if params:
                resp = requests.request(method, url, headers=headers,
                                        json=body, params=params, timeout=10)
            else:
                resp = requests.request(method, url, headers=headers,
                                        json=body, timeout=10)
            return resp.json()
        except Exception as e:
            print(f"[HuaweiIoT] API请求失败: {e}")
            return {"error": str(e)}

    def get_devices(self):
        """查询设备列表"""
        if self._simulated_mode:
            return self._get_simulated_devices()
        return self._request("GET", "/devices", params={"product_id": self.product_id})

    def get_device_shadow(self, device_id):
        """获取设备影子数据"""
        if self._simulated_mode:
            return self._get_simulated_shadow(device_id)
        return self._request("GET", f"/devices/{device_id}/shadow")

    def send_command(self, device_id, command_name, command_params):
        """向设备下发命令"""
        if self._simulated_mode:
            return self._send_simulated_command(device_id, command_name, command_params)
        body = {
            "service_id": "FireMonitor",
            "command_name": command_name,
            "paras": command_params
        }
        return self._request("POST", f"/devices/{device_id}/commands", body=body)

    def _get_simulated_devices(self):
        """返回模拟设备列表"""
        devices = Device.query.all()
        return {
            "devices": [d.to_dict() for d in devices]
        }

    def _get_simulated_shadow(self, device_id):
        """生成模拟设备影子数据"""
        device = Device.query.filter_by(device_id=device_id).first()
        if not device:
            return {"error": "设备不存在"}

        now = datetime.now()
        device_type = device.device_type

        shadow = {
            "device_id": device_id,
            "shadow": [{
                "service_id": "FireMonitor",
                "desired": {"status": "running"},
                "reported": {}
            }],
            "timestamp": now.strftime("%Y%m%dT%H%M%SZ")
        }

        if device_type == "smoke":
            # 烟雾传感器：模拟烟雾浓度
            base_smoke = random.uniform(100, 400)
            # 偶尔产生较高值模拟异常
            if random.random() < 0.15:
                base_smoke = random.uniform(500, 900)
            shadow["shadow"][0]["reported"] = {
                "smoke_concentration": round(base_smoke, 1),
                "smoke_status": "warning" if base_smoke > THRESHOLDS["smoke_concentration"]["warning"] else "normal",
                "battery_level": round(random.uniform(60, 100), 1),
                "device_id": device_id,
                "student_id": STUDENT_ID,
                "student_name": STUDENT_NAME
            }
        elif device_type == "temp_humidity":
            # 温湿度传感器
            temp = round(random.uniform(20, 45), 1)
            hum = round(random.uniform(30, 85), 1)
            if random.random() < 0.1:
                temp = round(random.uniform(50, 70), 1)
            shadow["shadow"][0]["reported"] = {
                "temperature": temp,
                "humidity": hum,
                "battery_level": round(random.uniform(60, 100), 1),
                "device_id": device_id,
                "student_id": STUDENT_ID,
                "student_name": STUDENT_NAME
            }

        return shadow

    def _send_simulated_command(self, device_id, command_name, command_params):
        """模拟命令下发响应"""
        return {
            "command_id": f"cmd_{int(time.time() * 1000)}",
            "device_id": device_id,
            "command_name": command_name,
            "status": "DELIVERED",
            "result": {"code": 0, "message": "命令执行成功（模拟）"}
        }


# ============================================================
# 模拟设备数据生成器（用于无真实设备时的开发测试）
# ============================================================
class DeviceSimulator:
    """设备模拟器：生成模拟传感器数据并写入数据库"""

    def __init__(self, app=None):
        self.app = app
        self._running = False
        self._thread = None

    def start(self):
        """启动模拟器"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._simulate_loop, daemon=True)
        self._thread.start()
        print("[Simulator] 设备模拟器已启动")

    def stop(self):
        """停止模拟器"""
        self._running = False
        print("[Simulator] 设备模拟器已停止")

    def _simulate_loop(self):
        """模拟数据生成循环"""
        while self._running:
            try:
                if self.app:
                    with self.app.app_context():
                        self._generate_simulated_data()
                time.sleep(5)  # 每5秒生成一次数据
            except Exception as e:
                print(f"[Simulator] 错误: {e}")
                time.sleep(5)

    def _generate_simulated_data(self):
        """生成模拟传感器数据并写入数据库"""
        devices = Device.query.all()
        for device in devices:
            data = self._create_sensor_data(device)
            if data:
                db.session.add(data)
                # 检测异常
                if data.is_abnormal:
                    self._create_alert(device, data)
        db.session.commit()
        print(f"[Simulator] {datetime.now().strftime('%H:%M:%S')} - 模拟数据已写入数据库")

    def _create_sensor_data(self, device):
        """为指定设备创建模拟传感器数据"""
        now = datetime.now()

        if device.device_type == "smoke":
            smoke = round(random.uniform(100, 400), 1)
            if random.random() < 0.15:
                smoke = round(random.uniform(500, 950), 1)

            is_abnormal = smoke > THRESHOLDS["smoke_concentration"]["warning"]
            smoke_status = "alarm" if smoke > THRESHOLDS["smoke_concentration"]["critical"] else (
                "warning" if smoke > THRESHOLDS["smoke_concentration"]["warning"] else "normal"
            )

            return SensorData(
                device_id=device.device_id,
                device_type=device.device_type,
                student_id=STUDENT_ID,
                smoke_concentration=smoke,
                smoke_status=smoke_status,
                battery_level=round(random.uniform(60, 100), 1),
                is_abnormal=is_abnormal,
                timestamp=now
            )

        elif device.device_type == "temp_humidity":
            temp = round(random.uniform(20, 45), 1)
            hum = round(random.uniform(30, 85), 1)
            if random.random() < 0.1:
                temp = round(random.uniform(50, 70), 1)

            is_abnormal = (
                temp > THRESHOLDS["temperature"]["warning"] or
                hum > THRESHOLDS["humidity"]["warning_high"] or
                hum < THRESHOLDS["humidity"]["warning_low"]
            )

            return SensorData(
                device_id=device.device_id,
                device_type=device.device_type,
                student_id=STUDENT_ID,
                temperature=temp,
                humidity=hum,
                battery_level=round(random.uniform(60, 100), 1),
                is_abnormal=is_abnormal,
                timestamp=now
            )

        return None

    def _create_alert(self, device, data):
        """创建告警记录"""
        if device.device_type == "smoke" and data.smoke_concentration:
            level = "critical" if data.smoke_concentration > THRESHOLDS["smoke_concentration"]["critical"] else "warning"
            alert = AlertRecord(
                device_id=device.device_id,
                device_name=device.device_name,
                alert_type="smoke",
                alert_level=level,
                alert_value=data.smoke_concentration,
                threshold_value=THRESHOLDS["smoke_concentration"][level],
                alert_message=f"烟雾浓度异常: {data.smoke_concentration}ppm (阈值: {THRESHOLDS['smoke_concentration'][level]}ppm)",
                student_id=STUDENT_ID
            )
            db.session.add(alert)

        elif device.device_type == "temp_humidity":
            if data.temperature and data.temperature > THRESHOLDS["temperature"]["warning"]:
                level = "critical" if data.temperature > THRESHOLDS["temperature"]["critical"] else "warning"
                alert = AlertRecord(
                    device_id=device.device_id,
                    device_name=device.device_name,
                    alert_type="temperature",
                    alert_level=level,
                    alert_value=data.temperature,
                    threshold_value=THRESHOLDS["temperature"][level],
                    alert_message=f"温度异常: {data.temperature}°C (阈值: {THRESHOLDS['temperature'][level]}°C)",
                    student_id=STUDENT_ID
                )
                db.session.add(alert)

            if data.humidity:
                if data.humidity > THRESHOLDS["humidity"]["warning_high"]:
                    alert = AlertRecord(
                        device_id=device.device_id,
                        device_name=device.device_name,
                        alert_type="humidity",
                        alert_level="warning",
                        alert_value=data.humidity,
                        threshold_value=THRESHOLDS["humidity"]["warning_high"],
                        alert_message=f"湿度过高: {data.humidity}% (阈值: {THRESHOLDS['humidity']['warning_high']}%)",
                        student_id=STUDENT_ID
                    )
                    db.session.add(alert)
                elif data.humidity < THRESHOLDS["humidity"]["warning_low"]:
                    alert = AlertRecord(
                        device_id=device.device_id,
                        device_name=device.device_name,
                        alert_type="humidity",
                        alert_level="warning",
                        alert_value=data.humidity,
                        threshold_value=THRESHOLDS["humidity"]["warning_low"],
                        alert_message=f"湿度过低: {data.humidity}% (阈值: {THRESHOLDS['humidity']['warning_low']}%)",
                        student_id=STUDENT_ID
                    )
                    db.session.add(alert)


# 全局实例
iot_client = HuaweiIoTClient()
device_simulator = DeviceSimulator()
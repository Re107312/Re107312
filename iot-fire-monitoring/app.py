# ============================================================
# 智慧消防监控系统 - Flask主应用
# 提供Web界面、REST API接口
# 学号: 20210001   姓名: 张三
# ============================================================

import json
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request

from config import (
    STUDENT_ID, STUDENT_NAME, SQLALCHEMY_DATABASE_URI,
    SECRET_KEY, DEBUG, THRESHOLDS, HUAWEI_IOTDA
)
from models import db, Device, SensorData, AlertRecord, CommandRecord, init_db
from huawei_iot import iot_client, device_simulator

# ---------- 日志配置 ----------
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = SECRET_KEY

    init_db(app)

    # 启动设备模拟器
    device_simulator.app = app
    device_simulator.start()

    return app


app = create_app()


# ============================================================
# 页面路由
# ============================================================

@app.route("/")
def index():
    """首页 - 仪表盘"""
    return render_template(
        "index.html",
        student_id=STUDENT_ID,
        student_name=STUDENT_NAME
    )


@app.route("/devices")
def devices_page():
    """设备列表页"""
    return render_template(
        "devices.html",
        student_id=STUDENT_ID,
        student_name=STUDENT_NAME
    )


@app.route("/history")
def history_page():
    """历史数据页"""
    return render_template(
        "history.html",
        student_id=STUDENT_ID,
        student_name=STUDENT_NAME
    )


@app.route("/charts")
def charts_page():
    """图表可视化页"""
    return render_template(
        "charts.html",
        student_id=STUDENT_ID,
        student_name=STUDENT_NAME
    )


@app.route("/commands")
def commands_page():
    """命令下发页"""
    return render_template(
        "commands.html",
        student_id=STUDENT_ID,
        student_name=STUDENT_NAME
    )


# ============================================================
# API - 设备管理
# ============================================================

@app.route("/api/devices")
def api_get_devices():
    """获取设备列表及在线状态"""
    try:
        devices = Device.query.all()
        return jsonify({
            "code": 0,
            "data": [d.to_dict() for d in devices],
            "count": len(devices)
        })
    except Exception as e:
        logger.error(f"获取设备列表失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/devices/<device_id>/status", methods=["PUT"])
def api_update_device_status(device_id):
    """更新设备在线状态"""
    try:
        device = Device.query.filter_by(device_id=device_id).first()
        if not device:
            return jsonify({"code": -1, "message": "设备不存在"}), 404
        data = request.get_json()
        if "status" in data:
            device.status = data["status"]
            if data["status"] == "online":
                device.last_online_time = datetime.now()
            db.session.commit()
            logger.info(f"设备 {device_id} 状态更新为: {data['status']}")
        return jsonify({"code": 0, "data": device.to_dict()})
    except Exception as e:
        logger.error(f"更新设备状态失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


# ============================================================
# API - 设备影子数据
# ============================================================

@app.route("/api/devices/shadow")
def api_get_all_shadows():
    """获取所有设备的影子数据"""
    try:
        devices = Device.query.all()
        shadows = []
        for device in devices:
            shadow = iot_client.get_device_shadow(device.device_id)
            shadows.append(shadow)
        return jsonify({"code": 0, "data": shadows})
    except Exception as e:
        logger.error(f"获取设备影子失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/devices/<device_id>/shadow")
def api_get_device_shadow(device_id):
    """获取单个设备影子数据"""
    try:
        shadow = iot_client.get_device_shadow(device_id)
        return jsonify({"code": 0, "data": shadow})
    except Exception as e:
        logger.error(f"获取设备 {device_id} 影子失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/devices/shadow/refresh")
def api_refresh_shadows():
    """手动刷新设备影子数据并写入数据库"""
    try:
        devices = Device.query.all()
        results = []
        for device in devices:
            shadow = iot_client.get_device_shadow(device.device_id)
            # 解析影子数据写入数据库
            save_result = _save_shadow_to_db(device, shadow)
            results.append({
                "device_id": device.device_id,
                "shadow": shadow,
                "db_saved": save_result
            })
        return jsonify({"code": 0, "data": results, "message": "影子数据刷新成功"})
    except Exception as e:
        logger.error(f"刷新影子数据失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


def _save_shadow_to_db(device, shadow):
    """将设备影子数据解析后写入数据库"""
    try:
        if "shadow" not in shadow or not shadow["shadow"]:
            return False

        reported = shadow["shadow"][0].get("reported", {})
        if not reported:
            return False

        now = datetime.now()
        is_abnormal = False

        if device.device_type == "smoke":
            smoke = reported.get("smoke_concentration", 0)
            smoke_status = reported.get("smoke_status", "normal")
            is_abnormal = smoke > THRESHOLDS["smoke_concentration"]["warning"]

            data = SensorData(
                device_id=device.device_id,
                device_type=device.device_type,
                student_id=STUDENT_ID,
                smoke_concentration=smoke,
                smoke_status=smoke_status,
                battery_level=reported.get("battery_level"),
                is_abnormal=is_abnormal,
                timestamp=now
            )

        elif device.device_type == "temp_humidity":
            temp = reported.get("temperature", 0)
            hum = reported.get("humidity", 0)
            is_abnormal = (
                temp > THRESHOLDS["temperature"]["warning"] or
                hum > THRESHOLDS["humidity"]["warning_high"] or
                hum < THRESHOLDS["humidity"]["warning_low"]
            )

            data = SensorData(
                device_id=device.device_id,
                device_type=device.device_type,
                student_id=STUDENT_ID,
                temperature=temp,
                humidity=hum,
                battery_level=reported.get("battery_level"),
                is_abnormal=is_abnormal,
                timestamp=now
            )
        else:
            return False

        db.session.add(data)
        db.session.commit()
        logger.info(f"[DB] 设备影子数据写入数据库成功: device={device.device_id}, "
                     f"type={device.device_type}, time={now.strftime('%Y-%m-%d %H:%M:%S')}")

        # 更新设备在线状态
        device.status = "online"
        device.last_online_time = now
        db.session.commit()

        return True
    except Exception as e:
        logger.error(f"[DB] 影子数据写入数据库失败: {e}")
        db.session.rollback()
        return False


# ============================================================
# API - 传感器数据（历史数据）
# ============================================================

@app.route("/api/data/sensor")
def api_get_sensor_data():
    """查询传感器历史数据（支持分类查询）"""
    try:
        device_id = request.args.get("device_id")
        device_type = request.args.get("device_type")
        is_abnormal = request.args.get("is_abnormal")
        limit = request.args.get("limit", 100, type=int)
        hours = request.args.get("hours", 24, type=int)

        query = SensorData.query

        # 分类查询过滤
        if device_id:
            query = query.filter_by(device_id=device_id)
        if device_type:
            query = query.filter_by(device_type=device_type)
        if is_abnormal is not None:
            query = query.filter_by(is_abnormal=is_abnormal.lower() == "true")

        # 时间范围过滤
        since = datetime.now() - timedelta(hours=hours)
        query = query.filter(SensorData.timestamp >= since)

        # 排序与分页
        query = query.order_by(SensorData.timestamp.desc()).limit(limit)

        data = [d.to_dict() for d in query.all()]
        return jsonify({"code": 0, "data": data, "count": len(data)})
    except Exception as e:
        logger.error(f"查询传感器数据失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/data/sensor/export")
def api_export_sensor_data():
    """导出传感器数据（用于验证数据库查询）"""
    try:
        all_data = SensorData.query.order_by(SensorData.timestamp.desc()).limit(500).all()
        result = []
        for d in all_data:
            result.append({
                "id": d.id,
                "device_id": d.device_id,
                "device_type": d.device_type,
                "student_id": d.student_id,
                "temperature": d.temperature,
                "humidity": d.humidity,
                "smoke_concentration": d.smoke_concentration,
                "smoke_status": d.smoke_status,
                "is_abnormal": d.is_abnormal,
                "timestamp": d.timestamp.strftime("%Y-%m-%d %H:%M:%S") if d.timestamp else None
            })
        logger.info(f"[DB] 数据库查询结果: 共 {len(result)} 条传感器数据记录")
        return jsonify({"code": 0, "data": result, "count": len(result)})
    except Exception as e:
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/data/stats")
def api_get_data_stats():
    """获取统计数据（用于图表）"""
    try:
        hours = request.args.get("hours", 24, type=int)
        since = datetime.now() - timedelta(hours=hours)

        # 烟雾数据
        smoke_data = SensorData.query.filter(
            SensorData.device_type == "smoke",
            SensorData.timestamp >= since
        ).order_by(SensorData.timestamp.asc()).all()

        # 温湿度数据
        th_data = SensorData.query.filter(
            SensorData.device_type == "temp_humidity",
            SensorData.timestamp >= since
        ).order_by(SensorData.timestamp.asc()).all()

        # 异常数据统计
        total_count = SensorData.query.filter(SensorData.timestamp >= since).count()
        abnormal_count = SensorData.query.filter(
            SensorData.timestamp >= since,
            SensorData.is_abnormal == True
        ).count()

        result = {
            "smoke": {
                "timestamps": [d.timestamp.strftime("%H:%M:%S") for d in smoke_data],
                "values": [d.smoke_concentration for d in smoke_data],
                "status": [d.smoke_status for d in smoke_data]
            },
            "temp_humidity": {
                "timestamps": [d.timestamp.strftime("%H:%M:%S") for d in th_data],
                "temperature": [d.temperature for d in th_data],
                "humidity": [d.humidity for d in th_data]
            },
            "statistics": {
                "total_records": total_count,
                "abnormal_records": abnormal_count,
                "normal_records": total_count - abnormal_count,
                "abnormal_rate": round(abnormal_count / total_count * 100, 1) if total_count > 0 else 0
            }
        }
        return jsonify({"code": 0, "data": result})
    except Exception as e:
        logger.error(f"获取统计数据失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


# ============================================================
# API - 告警管理
# ============================================================

@app.route("/api/alerts")
def api_get_alerts():
    """获取告警记录"""
    try:
        limit = request.args.get("limit", 50, type=int)
        is_handled = request.args.get("is_handled")

        query = AlertRecord.query
        if is_handled is not None:
            query = query.filter_by(is_handled=is_handled.lower() == "true")

        alerts = query.order_by(AlertRecord.created_at.desc()).limit(limit).all()
        return jsonify({"code": 0, "data": [a.to_dict() for a in alerts], "count": len(alerts)})
    except Exception as e:
        logger.error(f"获取告警记录失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/alerts/<int:alert_id>/handle", methods=["PUT"])
def api_handle_alert(alert_id):
    """处理告警"""
    try:
        alert = AlertRecord.query.get(alert_id)
        if not alert:
            return jsonify({"code": -1, "message": "告警记录不存在"}), 404
        alert.is_handled = True
        alert.handled_time = datetime.now()
        db.session.commit()
        return jsonify({"code": 0, "data": alert.to_dict()})
    except Exception as e:
        return jsonify({"code": -1, "message": str(e)}), 500


# ============================================================
# API - 命令下发
# ============================================================

@app.route("/api/commands")
def api_get_commands():
    """获取命令下发记录"""
    try:
        limit = request.args.get("limit", 50, type=int)
        commands = CommandRecord.query.order_by(
            CommandRecord.created_at.desc()
        ).limit(limit).all()
        return jsonify({"code": 0, "data": [c.to_dict() for c in commands], "count": len(commands)})
    except Exception as e:
        return jsonify({"code": -1, "message": str(e)}), 500


@app.route("/api/commands/send", methods=["POST"])
def api_send_command():
    """向设备下发命令"""
    try:
        data = request.get_json()
        device_id = data.get("device_id")
        command_name = data.get("command_name")
        command_params = data.get("command_params", {})

        if not device_id or not command_name:
            return jsonify({"code": -1, "message": "缺少必要参数"}), 400

        # 记录命令
        cmd_record = CommandRecord(
            device_id=device_id,
            command_name=command_name,
            command_params=json.dumps(command_params),
            status="pending",
            student_id=STUDENT_ID
        )
        db.session.add(cmd_record)
        db.session.commit()

        # 调用华为云API下发命令
        result = iot_client.send_command(device_id, command_name, command_params)

        # 更新命令状态
        if "error" in result:
            cmd_record.status = "failed"
            cmd_record.result_message = result["error"]
        else:
            cmd_record.status = "sent"
            cmd_record.result_message = json.dumps(result)
            cmd_record.executed_at = datetime.now()

        db.session.commit()
        logger.info(f"[CMD] 命令下发: device={device_id}, command={command_name}, params={command_params}")

        return jsonify({
            "code": 0,
            "data": {
                "command_record": cmd_record.to_dict(),
                "iot_response": result
            },
            "message": f"命令 {command_name} 已下发至设备 {device_id}"
        })
    except Exception as e:
        logger.error(f"命令下发失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


# ============================================================
# API - AI智能分析
# ============================================================

@app.route("/api/ai/analysis")
def api_ai_analysis():
    """AI智能分析：异常检测与趋势预测"""
    try:
        hours = request.args.get("hours", 24, type=int)
        since = datetime.now() - timedelta(hours=hours)

        import numpy as np
        from scipy import stats

        # 获取烟雾数据用于趋势分析
        smoke_records = SensorData.query.filter(
            SensorData.device_type == "smoke",
            SensorData.timestamp >= since
        ).order_by(SensorData.timestamp.asc()).all()

        # 获取温度数据用于趋势分析
        temp_records = SensorData.query.filter(
            SensorData.device_type == "temp_humidity",
            SensorData.timestamp >= since
        ).order_by(SensorData.timestamp.asc()).all()

        result = {
            "smoke_analysis": _analyze_smoke_trend(smoke_records),
            "temperature_analysis": _analyze_temp_trend(temp_records),
            "anomaly_summary": _get_anomaly_summary(since)
        }

        return jsonify({"code": 0, "data": result})
    except Exception as e:
        logger.error(f"AI分析失败: {e}")
        return jsonify({"code": -1, "message": str(e)}), 500


def _analyze_smoke_trend(records):
    """分析烟雾浓度趋势"""
    if len(records) < 5:
        return {"trend": "insufficient_data", "description": "数据不足，无法分析"}

    values = np.array([r.smoke_concentration for r in records if r.smoke_concentration])

    if len(values) < 5:
        return {"trend": "insufficient_data", "description": "有效数据不足"}

    x = np.arange(len(values))
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, values)

    avg = float(np.mean(values))
    max_val = float(np.max(values))
    min_val = float(np.min(values))
    std_val = float(np.std(values))

    # 趋势判断
    if slope > 0.5:
        trend = "rising"
        desc = f"烟雾浓度呈上升趋势（斜率: {slope:.2f}），需关注"
    elif slope < -0.5:
        trend = "falling"
        desc = f"烟雾浓度呈下降趋势，情况好转"
    else:
        trend = "stable"
        desc = "烟雾浓度趋势稳定"

    # 预测下一次值
    next_pred = float(slope * len(values) + intercept)

    return {
        "trend": trend,
        "description": desc,
        "statistics": {
            "average": round(avg, 1),
            "max": round(max_val, 1),
            "min": round(min_val, 1),
            "std": round(std_val, 2),
            "slope": round(float(slope), 4)
        },
        "prediction": {
            "next_value": round(max(0, next_pred), 1),
            "unit": "ppm"
        },
        "sample_count": len(values)
    }


def _analyze_temp_trend(records):
    """分析温度趋势"""
    if len(records) < 5:
        return {"trend": "insufficient_data", "description": "数据不足，无法分析"}

    values = np.array([r.temperature for r in records if r.temperature])

    if len(values) < 5:
        return {"trend": "insufficient_data", "description": "有效数据不足"}

    x = np.arange(len(values))
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, values)

    avg = float(np.mean(values))
    max_val = float(np.max(values))

    if slope > 0.3:
        trend = "rising"
        desc = f"温度呈上升趋势（斜率: {slope:.2f}），注意防火"
    elif slope < -0.3:
        trend = "falling"
        desc = "温度呈下降趋势，情况正常"
    else:
        trend = "stable"
        desc = "温度趋势稳定"

    next_pred = float(slope * len(values) + intercept)

    return {
        "trend": trend,
        "description": desc,
        "statistics": {
            "average": round(avg, 1),
            "max": round(max_val, 1),
            "slope": round(float(slope), 4)
        },
        "prediction": {
            "next_value": round(next_pred, 1),
            "unit": "°C"
        },
        "sample_count": len(values)
    }


def _get_anomaly_summary(since):
    """获取异常数据摘要"""
    abnormal_records = SensorData.query.filter(
        SensorData.timestamp >= since,
        SensorData.is_abnormal == True
    ).all()

    total_alerts = AlertRecord.query.filter(
        AlertRecord.created_at >= since
    ).count()

    unhandled = AlertRecord.query.filter(
        AlertRecord.created_at >= since,
        AlertRecord.is_handled == False
    ).count()

    return {
        "abnormal_data_points": len(abnormal_records),
        "total_alerts": total_alerts,
        "unhandled_alerts": unhandled,
        "risk_level": "high" if unhandled > 5 else ("medium" if unhandled > 2 else "low")
    }


# ============================================================
# API - 系统信息
# ============================================================

@app.route("/api/system/info")
def api_system_info():
    """获取系统信息"""
    return jsonify({
        "code": 0,
        "data": {
            "student_id": STUDENT_ID,
            "student_name": STUDENT_NAME,
            "project_name": "智慧消防监控系统",
            "platform": "华为云IoTDA",
            "thresholds": THRESHOLDS,
            "devices": HUAWEI_IOTDA["devices"]
        }
    })


# ============================================================
# 启动入口
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print(f"  智慧消防监控系统 (Smart Fire Monitoring System)")
    print(f"  学号: {STUDENT_ID}    姓名: {STUDENT_NAME}")
    print(f"  平台: 华为云IoTDA")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=DEBUG)
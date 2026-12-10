from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class SensorVersion(Base):
    __tablename__ = "sensor_versions"
    id = Column(Integer, primary_key=True, index=True)
    version = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    command_priorities = relationship("CommandPriority", back_populates="version")


class Sensor(Base):
    __tablename__ = "sensors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    internal_id = Column(String, unique=True, index=True)
    version_id = Column(Integer, ForeignKey("sensor_versions.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    version = relationship("SensorVersion")


class Bird(Base):
    __tablename__ = "birds"
    id = Column(Integer, primary_key=True, index=True)
    bird_name = Column(String, unique=True)


class SensorData(Base):
    __tablename__ = "sensor_data"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime)
    is_light = Column(Boolean)
    latitude = Column(Float)
    longitude = Column(Float)
    sensor_id = Column(Integer, ForeignKey("sensors.id"))

    sensor = relationship("Sensor")


class Commands(Base):
    __tablename__ = "commands"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    description = Column(String)
    params = Column(String)
    firmware_priorities = relationship("CommandPriority", back_populates="command")


class CommandPriority(Base):
    __tablename__ = "command_priority"
    firmware_id = Column(Integer, ForeignKey("sensor_versions.id"), primary_key=True)
    command_id = Column(Integer, ForeignKey("commands.id"), primary_key=True)
    priority = Column(Integer, default=0)

    version = relationship("SensorVersion", back_populates="command_priorities")
    command = relationship("Commands", back_populates="firmware_priorities")


class CommandStatus(Base):
    __tablename__ = "command_status"

    id = Column(Integer, primary_key=True, index=True)

    sensor_id = Column(Integer, ForeignKey("sensors.id"))
    command_id = Column(Integer, ForeignKey("commands.id"), nullable=False)
    firmware_id = Column(Integer, ForeignKey("sensor_versions.id"), nullable=False)
    priority = Column(Integer, nullable=False, default=0)

    status = Column(String(20), nullable=False, default="pending", index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at = Column(DateTime, nullable=True)

    command = relationship("Commands", backref="device_commands")
    firmware = relationship("SensorVersion", backref="device_commands")
    msg_number = Column(Integer, nullable=True)
    session_key = Column(Integer, nullable=True)

    __table_args__ = (
        # Для того чтоб быстро взять
        Index(
            "idx_device_pending",
            "sensor_id",
            "firmware_id",
            "status",
            priority.desc(),
            "created_at",
        ),
        # Униакльность комманды (без дубликатов) по связке sensor_id, firmware_id и command_id
        Index(
            "idx_sensor_cmd_unique_active",
            "sensor_id",
            "command_id",
            "firmware_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'sent')"),
        ),
    )

    def __repr__(self):
        return f"<DeviceCommand(id={self.id}, device={self.sensor_id}, cmd={self.command_id}, status={self.status})>"


# для устрйоств селектом пройтись, для админки  relationship

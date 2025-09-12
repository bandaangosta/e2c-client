import socket
import typer
from typing import Optional
from datetime import datetime

from e2c_client import E2CClient
from e2c_client.lib.utils.e2c_errors import E2C_ERRORS_DICT
from e2c_client.lib.utils.hosts import ALL_E2C_APE
from e2c_client.lib.utils.parse import parse_float, parse_uint, parse_uchar
from e2c_client.lib.utils.format import ValueUnit

from rich.console import Console
from rich.table import Table
from rich.text import Text

tools_app = typer.Typer(short_help="E2C utility commands")


@tools_app.callback()
def tools_app_callback():
    """
    General-purpose functions for E2C-controlled devices.

    Usage:

    \b
    e2c-client tools --help
    e2c-client tools temperature --host <host> --channel <channel> --node <node> # perform AMB monitor request for temperature
    e2c-client tools revision --host <host>
    e2c-client tools revision --all


    """


@tools_app.command(
    "temperature", short_help="Perform AMB monitor request for AMBSI temperature"
)
def temperature(
    host: Optional[str] = typer.Option(None, help="E2C hostname or IP address"),
    port: Optional[int] = typer.Option(2000, help="E2C socket server port"),
    channel: Optional[str] = typer.Option(None, help="LRU channel number"),
    node: Optional[str] = typer.Option(None, help="LRU node address"),
    verbose: Optional[bool] = typer.Option(False, help="Enable verbose output"),
):
    try:
        with E2CClient(host, port, verbose=verbose) as client:
            temp = client.get_temperature_c(
                E2CClient.converter(channel), E2CClient.converter(node)
            )
            print(f"Temperature: {temp} [C]")
    except Exception as e:
        print(f"Error: {str(e)}")


@tools_app.command("revision", short_help="Obtain E2C revision information")
def revision(
    host: Optional[str] = typer.Option(None, help="E2C hostname or IP address"),
    port: Optional[int] = typer.Option(2000, help="E2C socket server port"),
    verbose: Optional[bool] = typer.Option(False, help="Enable verbose output"),
    all: Optional[bool] = typer.Option(
        False, help="Obtain information for all E2Cs in APE"
    ),
):
    rcas = [
        0x30000,
        0x30004,
        0x30005,
    ]  # GET_PROTOCOL_REV_LEVEL, GET_SW_REV_LEVEL, GET_UBOOT_REV_LEVEL

    if not all:
        try:

            with E2CClient(host, port, verbose=verbose) as client:
                for rca in rcas:
                    error, data = client.send_request(
                        resource_id=0,
                        bus_id=client.E2C_INTERNAL_CHANNEL,
                        node_id=client.E2C_INTERNAL_NODE,
                        can_addr=rca,
                        mode=0,
                        data=b"",
                    )
                    if error == 0:
                        rev = ".".join(str(b) for b in data)
                        if rca == 0x30000:
                            print(f"Protocol revision: {rev}")
                        elif rca == 0x30004:
                            print(f"Software revision: {rev}")
                        elif rca == 0x30005:
                            print(f"U-Boot revision: {rev}")
                    else:
                        print(
                            f"Error retrieving revision for RCA {hex(rca)}: {error} "
                            f"({E2C_ERRORS_DICT.get(error, {}).get('description', '')})"
                        )

        except Exception as e:
            print(f"Error: {str(e)}")
    else:
        console = Console()
        console.print("[yellow]Please, wait...[/yellow]")
        table = Table(title="E2C Revision Information")
        table.add_column("Host", style="bold")
        table.add_column("Protocol Revision")
        table.add_column("Software Revision")
        table.add_column("U-Boot Revision")
        table.add_column("Errors")

        try:
            for e2c_host in ALL_E2C_APE:
                protocol_rev = software_rev = uboot_rev = ""
                errors = []
                try:
                    with E2CClient(
                        e2c_host, port, timeout=1, verbose=verbose
                    ) as client:
                        for rca in rcas:
                            error, data = client.send_request(
                                resource_id=0,
                                bus_id=client.E2C_INTERNAL_CHANNEL,
                                node_id=client.E2C_INTERNAL_NODE,
                                can_addr=rca,
                                mode=0,
                                data=b"",
                            )
                            rev = ".".join(str(b) for b in data) if error == 0 else ""
                            if rca == 0x30000:
                                protocol_rev = rev
                            elif rca == 0x30004:
                                software_rev = rev
                            elif rca == 0x30005:
                                uboot_rev = rev
                            if error != 0:
                                errors.append(
                                    f"RCA {hex(rca)}: {error} ({E2C_ERRORS_DICT.get(error, {}).get('description', '')})"
                                )
                except TimeoutError:
                    errors.append("Timeout connecting")
                except socket.gaierror:
                    errors.append("Host not found")
                except Exception as e:
                    errors.append(str(e))

                table.add_row(
                    e2c_host,
                    protocol_rev,
                    software_rev,
                    uboot_rev,
                    "\n".join(errors) if errors else "-",
                )
            console.print(table)
        except Exception as e:
            print(f"Error: {str(e)}")


@tools_app.command("cryo", short_help="Perform AMB monitor request for Cryostat status")
def cryo(
    host: Optional[str] = typer.Option(None, help="E2C hostname or IP address"),
    port: Optional[int] = typer.Option(2000, help="E2C socket server port"),
    verbose: Optional[bool] = typer.Option(False, help="Enable verbose output"),
    all: Optional[bool] = typer.Option(False, help="Obtain information for all E2Cs in APE"
    ),
):
    """See ALMA-40.00.00.00-70.35.25.00-E-ICD for references"""

    _CHANNEL = 1
    _NODE = 0x13
    _BASE_ADDR = 0x00000

    rcas = [
        # - Status -
        _BASE_ADDR + 0x0c048, # Suply Current: GET_SUPPLY_CURRENT_230v
        _BASE_ADDR + 0x0c034, # Backing pump: GET_BACKING_PUMP_ENABLE,

        # The following values are only available with the backing pump ON.
        _BASE_ADDR + 0x0c038, # Turbo pump: GET_TURBO_PUMP_ENABLE
        _BASE_ADDR + 0x0c03a, # Turbo pump speed: GET_TURBO_PUMP_SPEED
        _BASE_ADDR + 0x0c03c, # Gate valve: GET_GATE_VALVE_STATE
        _BASE_ADDR + 0x0c040, # Solenoid valve: GET_SOLENOID_VALVE_STAT

        # - Temperature -
        _BASE_ADDR + 0x0c000, #  0: 4K cryocooler: GET_TEMP0_TEMP
        _BASE_ADDR + 0x0c004, #  1: 4K plate near link1: GET_TEMP1_TEMP
        _BASE_ADDR + 0x0c008, #  2: 4K plate near link2: GET_TEMP2_TEMP
        _BASE_ADDR + 0x0c00c, #  3: 4K plate far side1: GET_TEMP3_TEMP
        _BASE_ADDR + 0x0c010, #  4: 4K plate far side2: GET_TEMP4_TEMP
        _BASE_ADDR + 0x0c014, #  5: 15K cryocooler: GET_TEMP5_TEMP
        _BASE_ADDR + 0x0c018, #  6: 15K plate near link: GET_TEMP6_TEMP
        _BASE_ADDR + 0x0c01c, #  7: 15K plate far side: GET_TEMP7_TEMP
        _BASE_ADDR + 0x0c020, #  8: 15K shield top: GET_TEMP8_TEMP
        _BASE_ADDR + 0x0c024, #  9: 110K cryocooler: GET_TEMP9_TEMP
        _BASE_ADDR + 0x0c028, # 10: 110K plate near link: GET_TEMP10_TEMP
        _BASE_ADDR + 0x0c02c, # 11: 110K plate far side: GET_TEMP11_TEMP
        _BASE_ADDR + 0x0c030, # 12: 110K shield top: GET_TEMP12_TEMP

        # - Vacuum Gauge -
        _BASE_ADDR + 0x0c046, # Vacuum gauge: GET_VACUUM_GAUGE_ENABLE
        _BASE_ADDR + 0x0c044, # Sensor 0: GET_VACUUM_GAUGE_SENSOR0_PRESSURE # Note this value is served in 2 formats (pascal, mbar).
        _BASE_ADDR + 0x0c045, # Sensor 1: GET_VACUUM_GAUGE_SENSOR1_PRESSURE # Note this value is served in 2 formats (pascal, mbar).
    ]

    if all:
        hosts = ALL_E2C_APE
    else:
        hosts = [host]

    console = Console()
    console.print("[yellow]Please, wait...[/yellow]")

    now = datetime.utcnow()
    table = Table(title=f"Cryostat AMB Monitor request ({now})")
    table.add_column("Host", style="bold")
    table.add_column("Suply Current")
    table.add_column("Pumping substate")
    table.add_column("Backing pump")
    table.add_column("Turbo pump")
    table.add_column("Turbo pump speed")
    table.add_column("Gate valve")
    table.add_column("Solenoid valve")
    table.add_column(" 0: 4K cryocooler")
    table.add_column(" 1: 4K plate near link1")
    table.add_column(" 2: 4K plate near link2")
    table.add_column(" 3: 4K plate far side1")
    table.add_column(" 4: 4K plate far side2")
    table.add_column(" 5: 15K cryocooler")
    table.add_column(" 6: 15K plate near link")
    table.add_column(" 7: 15K plate far side")
    table.add_column(" 8: 15K shield top")
    table.add_column(" 9: 110K cryocooler")
    table.add_column("10: 110K plate near link")
    table.add_column("11: 110K plate far side")
    table.add_column("12: 110K shield top")
    table.add_column("Vacuum gauge")
    table.add_column("Sensor 0")
    table.add_column("Sensor 1")
    table.add_column("Errors")

    for host in hosts:
        suply_current = pumping_substate = backing_pump = turbo_pump = \
        turbo_pump_speed = gate_valve = solenoid_valve = temp0 = temp1 = \
        temp2 = temp3 = temp4 = temp5 = temp6 = temp7 = temp8 = temp9 = temp10 = \
        temp11 = temp12 = vacuum_gauge = sensor0 = sensor1 = "N/A"

        # TODO: This is not a direct monitor point --> Pumping substate: getPumpingSubstate
        # We need to plan a way to get this value.
        pumping_substate = "UNKNOWN"

        errors = []
        try:
            with E2CClient(
                host, port, timeout=1, verbose=verbose
            ) as client:
                for rca in rcas:
                    error, data = client.send_request(
                        resource_id=0,
                        bus_id=_CHANNEL,
                        node_id=_NODE,
                        can_addr=rca,
                        mode=0,
                        data=b"",
                    )

                    if error == 0:
                        status = data[-1]
                        if status == 253: # Monitor point blocked by hardware.
                            continue
                        data = data[:-1] # Remove status byte

                        if rca == 0x0c048:
                            suply_current = str(ValueUnit("%2.2f" % parse_float(data), "A"))
                        elif rca == 0x0c034:
                            value = parse_uchar(data)
                            if value == 0:
                                backing_pump = "OFF"
                            elif value == 1:
                                backing_pump = "ON"
                        elif rca == 0x0c038:
                            value = parse_uchar(data)
                            if value == 0:
                                turbo_pump = "OFF"
                            elif value == 1:
                                turbo_pump = "ON"
                        elif rca == 0x0c03a:
                            value = parse_uchar(data)
                            if value == 0:
                                turbo_pump_speed = "Low"
                            elif value == 1:
                                turbo_pump_speed = "High"
                        elif rca == 0x0c03c:
                            value = parse_uchar(data)
                            if value == 0:
                                gate_valve = "CLOSED"
                            elif value == 1:
                                gate_valve = "OPEN"
                            elif value == 2:
                                gate_valve = "UNKNOWN"
                            elif value == 3:
                                gate_valve = "ERROR"
                            elif value == 4:
                                gate_valve = "OVER-CURRENT"
                        elif rca == 0x0c040:
                            value = parse_uchar(data)
                            if value == 0:
                                solenoid_valve = "CLOSED"
                            elif value == 1:
                                solenoid_valve = "OPEN"
                            elif value == 2:
                                solenoid_valve = "UNKNOWN"
                            elif value == 3:
                                gate_valve = "ERROR"
                        elif rca == 0x0c000:
                            temp0 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c004:
                            temp1 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c008:
                            temp2 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c00c:
                            temp3 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c010:
                            temp4 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c014:
                            temp5 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c018:
                            temp6 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c01c:
                            temp7 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c020:
                            temp8 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c024:
                            temp9 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c028:
                            temp10 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c02c:
                            temp11 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c030:
                            temp12 = str(ValueUnit("%2.2f" % parse_float(data), "K"))
                        elif rca == 0x0c046:
                            vacuum_gauge = Text("ON") if parse_uchar(data) == 0 else Text("OFF")
                        elif rca == 0x0c044:
                            scaleVacuumGaugeSensor0Pressure = 100.0
                            offsetVacuumGaugeSensor0Pressure = 0.0
                            value = parse_float(data) * scaleVacuumGaugeSensor0Pressure + offsetVacuumGaugeSensor0Pressure
                            value_mbar = "%.4e" % parse_float(data)
                            sensor0 = Text(str(ValueUnit(value_mbar, "mbar")))
                        elif rca == 0x0c045:
                            scaleVacuumGaugeSensor1Pressure = 100.0
                            offsetVacuumGaugeSensor1Pressure = 0.0
                            value = (parse_float(data) * scaleVacuumGaugeSensor1Pressure) + offsetVacuumGaugeSensor1Pressure
                            value_mbar = "%.2f" % parse_float(data)
                            sensor1 = Text(str(ValueUnit(value_mbar, "mbar")))
                    else:
                        errors.append(
                            f"RCA {hex(rca)}: {error} ({E2C_ERRORS_DICT.get(error, {}).get('description', '')})"
                        )

        except TimeoutError:
            errors.append("Timeout connecting")
        except socket.gaierror:
            errors.append("Host not found")
        except Exception as e:
            errors.append(str(e))

        table.add_row(
            host,
            suply_current,
            pumping_substate,
            backing_pump,
            turbo_pump,
            turbo_pump_speed,
            gate_valve,
            solenoid_valve,
            temp0,
            temp1,
            temp2,
            temp3,
            temp4,
            temp5,
            temp6,
            temp7,
            temp8,
            temp9,
            temp10,
            temp11,
            temp12,
            vacuum_gauge,
            sensor0,
            sensor1,
            "\n".join(errors) if errors else "-",
        )

    console.print(table)


@tools_app.command("cmpr", short_help="Perform AMB monitor request for Compressor status")
def cmpr(
    host: Optional[str] = typer.Option(None, help="E2C hostname or IP address"),
    port: Optional[int] = typer.Option(2000, help="E2C socket server port"),
    verbose: Optional[bool] = typer.Option(False, help="Enable verbose output"),
    all: Optional[bool] = typer.Option(False, help="Obtain information for all E2Cs in APE"),
):
    """See ALMA-40.04.05.00-70.35.25.00-B-ICD for references"""

    _CHANNEL = 3
    _NODE = 0x25

    rcas = [
        0x0000A, # Compressor Drive: GET_COMPRESSOR_DRIVE_INDICATION_ON
        0x0000F, # Compressor Interlock: GET_COMPRESSOR_INTERLOCK_OVERRIDE
        0x00007, # Line Preassure: GET_COMPRESSOR_SUPLY_PREASSURE
        0x00005, # Line Preassure: GET_COMPRESSOR_RET_PREASSURE
        0x00001, # Compressor Temp: GET_COMPRESSOR_TEMP_1
        0x00002, # Compressor Temp: GET_COMPRESSOR_TEMP_2
        0x00003, # Compressor Temp: GET_COMPRESSOR_TEMP_3
        0x00004, # Compressor Temp: GET_COMPRESSOR_TEMP_4
        0x00006, # Compressor Aux 2: GET_COMPRESSOR_AUX_2
        0x00010, # Compressor ECU Type: GET_COMPRESSOR_ECU_TYPE
        0x00013, # Time since last power: GET_COMPRESSOR_TIME_SINCE_LAST_POWER_ON
        0x00014, # Time since last power: GET_COMPRESSOR_TIME_SINCE_LAST_POWER_OFF
        0x00011, # Fault Status Error: GET_COMPRESSOR_FAULT_STATUS_ERROR: 0x00011
        0x00008, # Compressor Alarms: GET_COMPRESSOR_PREASURE_ALARM
        0x00009, # Compressor Alarms: GET_COMPRESSOR_TEMP_ALARM
        0x0000B, # Compressor ICCU Error: GET_COMPRESSOR_ICCU_STATUS_ERROR
        0x0000C, # Compressor ICCU Error: GET_COMPRESSOR_ICCU_CABLE_DETECT_ERROR
        0x0000D, # Compressor FETIM Error: GET_COMPRESSOR_FETIM_STATUS_ERROR
        0x0000E  # Compressor FETIM Error: GET_COMPRESSOR_FETIM_CABLE_ERROR
    ]

    if all:
        hosts = ALL_E2C_APE
    else:
        hosts = [host]

    console = Console()
    console.print("[yellow]Please, wait...[/yellow]")

    now = datetime.utcnow()
    table = Table(title=f"Compressor AMB Monitor request ({now})")
    table.add_column("Host", style="bold")
    table.add_column("Compressor Drive")
    table.add_column("Compressor Interlock")
    table.add_column("Line Pressure Suply")
    table.add_column("Line Pressure Return")
    table.add_column("Compressor Temp 1")
    table.add_column("Compressor Temp 2")
    table.add_column("Compressor Temp 3")
    table.add_column("Compressor Temp 4")
    table.add_column("Compressor Aux 2")
    table.add_column("Compressor ECU Type")
    table.add_column("Time since last power ON")
    table.add_column("Time since last power OFF")
    table.add_column("Fault Status Error")
    table.add_column("Compressor Alarms Pressure")
    table.add_column("Compressor Alarms Temperature")
    table.add_column("Compressor ICCU Error Status")
    table.add_column("Compressor ICCU Error Cable")
    table.add_column("Compressor FETIM Error Status")
    table.add_column("Compressor FETIM Error Cable")
    table.add_column("Errors")

    for host in hosts:
        comp_drive = comp_interlock = pressure_suply = pressure_return = \
        comp_temp1 = comp_temp2 = comp_temp3 = comp_temp4 = comp_aux2 = \
        comp_ecu = time_since_on = time_since_off = fault_status = \
        alarm_pressure = alarm_temperature = iccu_status = iccu_cable = \
        fetim_status = fetim_cable = "N/A"

        errors = []
        try:
            with E2CClient(
                host, port, timeout=1, verbose=verbose
            ) as client:
                for rca in rcas:
                    error, data = client.send_request(
                        resource_id=0,
                        bus_id=_CHANNEL,
                        node_id=_NODE,
                        can_addr=rca,
                        mode=0,
                        data=b"",
                    )

                    if error == 0:
                        bit0 = data[0] == 1

                        if rca == 0x0000A:
                            comp_drive = (Text("ON", style="bold green") if bit0 else Text("OFF", style="bold red"))
                        elif rca == 0x0000F:
                            comp_interlock = ("Override" if bit0 else "Nominal")
                        elif rca == 0x00007:
                            pressure_suply = str(ValueUnit("%2.2f" % parse_float(data), "MPa"))
                        elif rca == 0x00005:
                            pressure_return = str(ValueUnit("%2.2f" % parse_float(data), "MPa"))
                        elif rca == 0x00001:
                            comp_temp1 = str(ValueUnit("%2.2f" % (parse_float(data) + 273.0), "K"))
                        elif rca == 0x00002:
                            comp_temp2 = str(ValueUnit("%2.2f" % (parse_float(data) + 273.0), "K"))
                        elif rca == 0x00003:
                            comp_temp3 = str(ValueUnit("%2.2f" % (parse_float(data) + 273.0), "K"))
                        elif rca == 0x00004:
                            comp_temp4 = str(ValueUnit("%2.2f" % (parse_float(data) + 273.0), "K"))
                        elif rca == 0x00006:
                            slope = 4.0
                            comp_aux2 = Text(str(ValueUnit("%2.2f" % parse_float(data)*slope, "mA")))
                        elif rca == 0x00010:
                            comp_ecu = ("Japanese unit" if bit0 else "European unit")
                        elif rca == 0x00013:
                            time_since_on = str(ValueUnit("%2.2f" % parse_uint(data), "Sec"))
                        elif rca == 0x00014:
                            time_since_off = str(ValueUnit("%2.2f" % parse_uint(data), "Sec"))
                        elif rca == 0x00011:
                            fault_status = str(bit0)
                        elif rca == 0x00008:
                            alarm_pressure = str(bit0)
                        elif rca == 0x00009:
                            alarm_temperature = str(bit0)
                        elif rca == 0x0000B:
                            iccu_status = str(bit0)
                        elif rca == 0x0000C:
                            iccu_cable = str(bit0)
                        elif rca == 0x0000D:
                            fetim_status = str(bit0)
                        elif rca == 0x0000E:
                            fetim_cable = str(bit0)

                    else:
                        errors.append(
                            f"RCA {hex(rca)}: {error} ({E2C_ERRORS_DICT.get(error, {}).get('description', '')})"
                        )

        except TimeoutError:
            errors.append("Timeout connecting")
        except socket.gaierror:
            errors.append("Host not found")
        except Exception as e:
            errors.append(str(e))

        table.add_row(
            host,
            comp_drive,
            comp_interlock,
            pressure_suply,
            pressure_return,
            comp_temp1,
            comp_temp2,
            comp_temp3,
            comp_temp4,
            comp_aux2,
            comp_ecu,
            time_since_on,
            time_since_off,
            fault_status,
            alarm_pressure,
            alarm_temperature,
            iccu_status,
            iccu_cable,
            fetim_status,
            fetim_cable,
            "\n".join(errors) if errors else "-",
        )

    console.print(table)


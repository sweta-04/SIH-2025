import subprocess
import platform
import os
import re
from datetime import datetime


def run_command(cmd):
    """Execute system command and return output"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        return result.stdout, result.stderr, result.returncode
    except Exception as e:
        print(f"Error running command: {e}")
        return "", str(e), 1


def get_detailed_drive_info(drive_path):
    system = platform.system().lower()
    
    if system == "windows":
        smartctl_cmd = f"smartctl -i {drive_path}"
        hdparm_cmd = f"hdparm -N {drive_path}"  
    else:
        smartctl_cmd = f"sudo smartctl -i {drive_path}"
        hdparm_cmd = f"sudo hdparm -N {drive_path}"
    
    drive_info = {}
    
    stdout, stderr, returncode = run_command(smartctl_cmd)
    
    # Debug print to check raw smartctl output
    print("DEBUG smartctl output:\n", stdout)
    print("DEBUG smartctl errors:\n", stderr)
    
    if returncode == 0:
        for line in stdout.split('\n'):
            line = line.strip()
            
            # Updated keys matching your PowerShell smartctl output
            if 'Device Model:' in line or 'Model Name:' in line or 'Model Number:' in line:
                drive_info['device_model'] = line.split(':', 1)[1].strip()
            elif 'Model Family:' in line:
                drive_info['model_family'] = line.split(':', 1)[1].strip()
            elif 'Serial Number:' in line:
                drive_info['serial_number'] = line.split(':', 1)[1].strip()
            elif 'Firmware Version:' in line:
                drive_info['firmware_version'] = line.split(':', 1)[1].strip()
            elif 'User Capacity:' in line or 'Namespace 1 Size/Capacity:' in line:
                capacity_match = re.search(r'\[(.*?)\]', line)
                if capacity_match:
                    drive_info['capacity'] = capacity_match.group(1)
                else:
                    bytes_match = re.search(r'([\d,]+)\s*bytes', line)
                    if bytes_match:
                        bytes_val = int(bytes_match.group(1).replace(',', ''))
                        gb_val = round(bytes_val / (1024**3), 2)
                        drive_info['capacity'] = f"{gb_val} GB"
            elif 'Sector Size:' in line:
                drive_info['sector_size'] = line.split(':', 1)[1].strip()
            elif 'Rotation Rate:' in line:
                drive_info['rotation_rate'] = line.split(':', 1)[1].strip()
            elif 'Form Factor:' in line:
                drive_info['form_factor'] = line.split(':', 1)[1].strip()
    
    hpa_info = check_hpa_status(drive_path)
    drive_info.update(hpa_info)
    
    dco_info = check_dco_status(drive_path)
    drive_info.update(dco_info)
    
    return drive_info


def check_hpa_status(drive_path):
    hpa_info = {
        'hpa_present': False,
        'hpa_unlocked': False,
        'hpa_original_capacity': 'Unknown',
        'hpa_current_capacity': 'Unknown'
    }
    
    system = platform.system().lower()
    cmd = f"hdparm -N {drive_path}" if system != "windows" else f"hdparm -N {drive_path}"
    
    stdout, stderr, returncode = run_command(cmd)
    
    if returncode == 0:
        for line in stdout.split('\n'):
            if 'max sectors' in line.lower() and '/' in line:
                parts = line.split('=')[1].strip().split('/')
                if len(parts) == 2:
                    hpa_info['hpa_present'] = True
                    hpa_info['hpa_current_capacity'] = parts[0].strip()
                    hpa_info['hpa_original_capacity'] = parts[1].strip()
                    hpa_info['hpa_unlocked'] = parts[0].strip() == parts[1].strip()
    
    return hpa_info


def check_dco_status(drive_path):
    dco_info = {
        'dco_present': False,
        'dco_restored': False,
        'dco_status': 'Not found'
    }
    
    system = platform.system().lower()
    cmd = f"hdparm --dco-identify {drive_path}" if system != "windows" else f"hdparm --dco-identify {drive_path}"
    
    stdout, stderr, returncode = run_command(cmd)
    
    if 'dco' in stdout.lower():
        dco_info['dco_present'] = True
        if 'restored' in stdout.lower() or 'default' in stdout.lower():
            dco_info['dco_restored'] = True
            dco_info['dco_status'] = 'Present, restored to defaults'
        else:
            dco_info['dco_status'] = 'Present, needs restoration'
    else:
        dco_info['dco_status'] = 'Not present'
    
    return dco_info


def create_comprehensive_certificate(drive_path, wipe_details):
    print(f"Gathering drive info for {drive_path}...")
    drive_info = get_detailed_drive_info(drive_path)
    
    system_info = {
        'operator': os.getenv('USERNAME') or os.getenv('USER') or 'System',
        'hostname': os.getenv('COMPUTERNAME') or os.getenv('HOSTNAME') or 'Unknown',
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'platform': platform.system(),
        'platform_version': platform.release()
    }
    
    certificate = {
        "device_model": drive_info.get('device_model', 'Unknown'),
        "model_family": drive_info.get('model_family', 'Unknown'),
        "serial_number": drive_info.get('serial_number', 'Unknown'),
        "firmware_version": drive_info.get('firmware_version', 'Unknown'),
        "capacity": drive_info.get('capacity', 'Unknown'),
        "sector_size": drive_info.get('sector_size', 'Unknown'),
        "rotation_rate": drive_info.get('rotation_rate', 'Unknown'),
        "form_factor": drive_info.get('form_factor', 'Unknown'),
        "drive_path": drive_path,
        "hpa_present": drive_info.get('hpa_present', False),
        "hpa_unlocked": drive_info.get('hpa_unlocked', False),
        "hpa_original_capacity": drive_info.get('hpa_original_capacity', 'N/A'),
        "hpa_current_capacity": drive_info.get('hpa_current_capacity', 'N/A'),
        "dco_present": drive_info.get('dco_present', False),
        "dco_restored": drive_info.get('dco_restored', False),
        "dco_status": drive_info.get('dco_status', 'Unknown'),
        "wipe_method": wipe_details.get('wipe_method', 'Unknown'),
        "passes": wipe_details.get('passes', 1),
        "wipe_status": wipe_details.get('wipe_status', 'Unknown'),
        "wipe_start_time": wipe_details.get('start_time', 'Unknown'),
        "wipe_end_time": wipe_details.get('end_time', 'Unknown'),
        "operator": system_info['operator'],
        "hostname": system_info['hostname'],
        "timestamp": system_info['timestamp'],
        "platform": system_info['platform'],
        "platform_version": system_info['platform_version'],
    }
    
    return certificate

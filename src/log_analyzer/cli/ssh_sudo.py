# Copyright 2025 Roy Kim - Customized Code
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
SSH-Sudo Utility - Execute remote commands via SSH with sudo support.

This utility provides a command-line interface for executing commands on remote
servers via SSH with optional sudo privilege escalation. It uses the existing
SSH configuration and supports password prompts through PTY allocation.

Features:
- SSH-like command syntax: ssh-sudo [user@]host command
- SSH key-based authentication
- Interactive sudo password prompts
- Environment variable configuration
- Hostname normalization for password lookup
- Stdio text output support
- Backward compatible with legacy --host/--command syntax

Usage (SSH-like format - recommended):
    ssh-sudo ansible@web01 tail -n 100 /var/log/messages
    ssh-sudo --sudo ansible@web01 cat /var/log/secure
    ssh-sudo -p 2222 ansible@web01 uptime
    ssh-sudo -u ansible web01 whoami
    ssh-sudo -p 2222 -u ansible -t 60 web01 uptime
    ssh-sudo ansible@web01 -- ls -la /var/log  # Use -- for commands with flags

Usage (Legacy format - still supported):
    ssh-sudo --host web01 --command "tail -n 100 /var/log/messages"
    ssh-sudo --host web01 --sudo --command "cat /var/log/secure"
    ssh-sudo --host web01 --port 2222 --user ansible --command "journalctl -u nginx"

Environment Variables:
    SSH_KEY_PATH: Default SSH key path (~/.ssh/id_rsa)
    SSH_USERNAME: Default SSH username (ubuntu)
    SSH_TIMEOUT: Default SSH timeout in seconds (30)
    SSH_SUDO_PASSWORD_<HOSTNAME>: Sudo password for specific host
    SSH_SUDO_PASSWORD_DEFAULT: Default sudo password fallback

Copyright 2025 Roy Kim - Customized Code
Licensed under the Apache License, Version 2.0
"""

import sys
import os
import argparse
import re
from pathlib import Path
from typing import Optional, Tuple

import paramiko
from dotenv import load_dotenv
from ..logs.ssh_interactive import InteractiveSSHExecutor


def normalize_hostname(hostname: str) -> str:
    """
    Normalize hostname for environment variable lookup.

    Converts:
    - web-server-01.example.com -> WEB_SERVER_01
    - provisioner.customized.local -> PROVISIONER
    - app01 -> APP01

    Args:
        hostname: Hostname or FQDN

    Returns:
        Normalized hostname string (uppercase, dashes to underscores, no domain)

    Example:
        >>> normalize_hostname("web-server-01.example.com")
        'WEB_SERVER_01'
        >>> normalize_hostname("provisioner")
        'PROVISIONER'
    """
    # Remove domain suffix (everything after first dot)
    short_hostname = hostname.split('.')[0]

    # Replace dashes with underscores
    normalized = short_hostname.replace('-', '_')

    # Uppercase
    return normalized.upper()


def get_sudo_password(hostname: str) -> Optional[str]:
    """
    Get sudo password from environment variables.

    Lookup order:
    1. SSH_SUDO_PASSWORD_<NORMALIZED_HOSTNAME>
    2. SSH_SUDO_PASSWORD_DEFAULT

    Args:
        hostname: Hostname to lookup password for

    Returns:
        Sudo password string or None if not found

    Example:
        >>> os.environ['SSH_SUDO_PASSWORD_WEB01'] = 'secret'
        >>> get_sudo_password('web01.example.com')
        'secret'
    """
    # Try host-specific password
    normalized = normalize_hostname(hostname)
    env_var = f'SSH_SUDO_PASSWORD_{normalized}'
    password = os.getenv(env_var)

    if password:
        return password

    # Fall back to default password
    return os.getenv('SSH_SUDO_PASSWORD_DEFAULT')


def execute_ssh_command(
    host: str,
    command: str,
    username: str = 'ubuntu',
    port: int = 22,
    ssh_key_path: str = '~/.ssh/id_rsa',
    use_sudo: bool = False,
    timeout: int = 30
) -> Tuple[str, int]:
    """
    Execute command on remote host via SSH.

    Args:
        host: Remote hostname or IP address
        command: Shell command to execute
        username: SSH username (default: ubuntu)
        port: SSH port (default: 22)
        ssh_key_path: Path to SSH private key
        use_sudo: Whether to use sudo (default: False)
        timeout: SSH timeout in seconds (default: 30)

    Returns:
        Tuple of (output_string, exit_code)

    Raises:
        Exception: If SSH connection or command execution fails
    """
    # Expand ssh key path
    key_path = Path(ssh_key_path).expanduser()

    # Prepend sudo if requested
    if use_sudo:
        command = f'sudo {command}'

    # Create SSH client
    ssh_client = paramiko.SSHClient()
    ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        # Connect to remote host
        ssh_client.connect(
            hostname=host,
            port=port,
            username=username,
            key_filename=str(key_path),
            timeout=timeout
        )

        # Execute command
        if use_sudo:
            # Use interactive executor for sudo commands
            executor = InteractiveSSHExecutor(ssh_client)
            sudo_password = get_sudo_password(host)

            try:
                output = executor.execute(
                    command=command,
                    sudo_password=sudo_password,
                    timeout=timeout
                )
                return (output, 0)
            except Exception as e:
                return (str(e), 1)
        else:
            # Use regular exec_command for non-sudo
            stdin, stdout, stderr = ssh_client.exec_command(command)

            # Read output
            output = stdout.read().decode('utf-8', errors='replace')
            error_output = stderr.read().decode('utf-8', errors='replace')

            # Check exit status
            exit_code = stdout.channel.recv_exit_status()

            # Return error output if command failed
            if exit_code != 0 and error_output:
                return (error_output, exit_code)

            return (output, exit_code)

    finally:
        ssh_client.close()


def parse_ssh_destination(destination: str) -> Tuple[Optional[str], str]:
    """
    Parse SSH destination in user@host format.

    Args:
        destination: SSH destination string (user@host or just host)

    Returns:
        Tuple of (username, hostname)

    Example:
        >>> parse_ssh_destination("ansible@web01.example.com")
        ('ansible', 'web01.example.com')
        >>> parse_ssh_destination("web01.example.com")
        (None, 'web01.example.com')
    """
    if '@' in destination:
        user, host = destination.split('@', 1)
        return (user, host)
    return (None, destination)


def create_parser() -> argparse.ArgumentParser:
    """
    Create argument parser for ssh-sudo utility.

    Supports two syntax styles:
    1. SSH-like: ssh-sudo [OPTIONS] [user@]host command [args...]
    2. Legacy: ssh-sudo --host HOST --command COMMAND [OPTIONS]

    Returns:
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(
        prog='ssh-sudo',
        description='Execute remote commands via SSH with sudo support',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # SSH-like format (recommended)
  ssh-sudo ansible@web01 tail -n 100 /var/log/messages
  ssh-sudo web01 uptime
  ssh-sudo --sudo ansible@web01 cat /var/log/secure
  ssh-sudo -p 2222 ansible@web01 whoami
  ssh-sudo -u ansible web01 whoami
  ssh-sudo -p 2222 -u ansible -t 60 web01 uptime

  # For commands with flags starting with -, use -- separator
  ssh-sudo ansible@web01 -- ls -la /var/log

  # Legacy format (still supported)
  ssh-sudo --host web01 --command "tail -n 100 /var/log/messages"
  ssh-sudo --host web01 --sudo --command "cat /var/log/secure"
  ssh-sudo --host web01 --port 2222 --user ansible --command "journalctl -u nginx"

Environment Variables:
  SSH_KEY_PATH              Default SSH key path (default: ~/.ssh/id_rsa)
  SSH_USERNAME              Default SSH username (default: ubuntu)
  SSH_TIMEOUT               Default SSH timeout in seconds (default: 30)
  SSH_SUDO_PASSWORD_<HOST>  Sudo password for specific host (normalized)
  SSH_SUDO_PASSWORD_DEFAULT Default sudo password fallback

For more information, see: https://github.com/yourusername/AI-log-analyzer
        """
    )

    # Optional switches (must come before positional args)
    parser.add_argument(
        '--sudo',
        action='store_true',
        help='Execute command with sudo (requires SSH_SUDO_PASSWORD_* in environment)'
    )

    parser.add_argument(
        '-p', '--port',
        type=int,
        default=22,
        help='SSH port (default: %(default)s)'
    )

    parser.add_argument(
        '--ssh-key',
        default=os.getenv('SSH_KEY_PATH', '~/.ssh/id_rsa'),
        help='Path to SSH private key (default: %(default)s or SSH_KEY_PATH env var)'
    )

    parser.add_argument(
        '-t', '--timeout',
        type=int,
        default=int(os.getenv('SSH_TIMEOUT', '30')),
        help='SSH timeout in seconds (default: %(default)s or SSH_TIMEOUT env var)'
    )

    parser.add_argument(
        '-u', '--user',
        default=None,
        help='SSH username (overrides user from [user@]host format, default: %(default)s or SSH_USERNAME env var)'
    )

    # Legacy options (kept for backward compatibility)
    parser.add_argument(
        '--host',
        default=None,
        help='Remote hostname or IP address (legacy format, use positional [user@]host instead)'
    )

    parser.add_argument(
        '--command',
        default=None,
        help='Shell command to execute (legacy format, use positional command [args...] instead)'
    )

    # Positional arguments for SSH-like format
    parser.add_argument(
        'destination',
        nargs='?',
        default=None,
        help='SSH destination: [user@]host'
    )

    parser.add_argument(
        'command_args',
        nargs='*',
        default=[],
        help='Command and arguments to execute'
    )

    return parser


def main() -> int:
    """
    Main entry point for ssh-sudo utility.

    Supports two formats:
    1. SSH-like: ssh-sudo [OPTIONS] [user@]host command [args...]
    2. Legacy: ssh-sudo --host HOST --command COMMAND [OPTIONS]

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    # Load environment variables from .env file
    load_dotenv()

    parser = create_parser()
    args = parser.parse_args()

    # Determine which format is being used and extract host, user, command
    if args.destination:
        # SSH-like format: ssh-sudo [user@]host command [args...]
        dest_user, host = parse_ssh_destination(args.destination)

        # User priority: --user flag > user@host > SSH_USERNAME env > default
        if args.user:
            username = args.user
        elif dest_user:
            username = dest_user
        else:
            username = os.getenv('SSH_USERNAME', 'ubuntu')

        # Command is the positional args joined together
        if not args.command_args:
            print("Error: Command required. Usage: ssh-sudo [OPTIONS] [user@]host command [args...]",
                  file=sys.stderr)
            sys.exit(1)
        command = ' '.join(args.command_args)

    elif args.host and args.command:
        # Legacy format: ssh-sudo --host HOST --command COMMAND
        host = args.host
        username = args.user if args.user else os.getenv('SSH_USERNAME', 'ubuntu')
        command = args.command

    else:
        # Neither format provided correctly
        print("Error: Invalid arguments. Use either:", file=sys.stderr)
        print("  ssh-sudo [OPTIONS] [user@]host command [args...]", file=sys.stderr)
        print("  ssh-sudo --host HOST --command COMMAND [OPTIONS]", file=sys.stderr)
        sys.exit(1)

    try:
        # Execute command
        output, exit_code = execute_ssh_command(
            host=host,
            command=command,
            username=username,
            port=args.port,
            ssh_key_path=args.ssh_key,
            use_sudo=args.sudo,
            timeout=args.timeout
        )

        # Write output to stdout
        print(output, end='')

        return exit_code

    except FileNotFoundError as e:
        print(f"Error: SSH key not found: {e}", file=sys.stderr)
        return 1
    except paramiko.AuthenticationException as e:
        print(f"Error: SSH authentication failed: {e}", file=sys.stderr)
        return 1
    except paramiko.SSHException as e:
        print(f"Error: SSH connection failed: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

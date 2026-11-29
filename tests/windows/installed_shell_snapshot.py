"""Read both player namespaces, neighboring players and Explorer choices."""
def snapshot():
    import winreg
    result = {}
    def visit(path):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                children, count, _ = winreg.QueryInfoKey(key)
                entries = [winreg.EnumValue(key, i) for i in range(count)]
                result[path] = [[name, {'binaryHex': value.hex()} if isinstance(value, bytes) else value, kind]
                                for name, value, kind in entries]
                names = [winreg.EnumKey(key, i) for i in range(children)]
            for name in names:
                visit(path+'\\'+name)
        except FileNotFoundError:
            pass
    for base in ['Software\\Classes', 'Software', 'Software\\Classes\\Applications']:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base) as key:
                names = [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
            for name in names:
                if name.casefold().startswith(('foxicmp', 'foxiqmp', 'mpc')):
                    visit(base+'\\'+name)
        except FileNotFoundError:
            pass
    for path in ['Software\\Classes\\SystemFileAssociations', 'Software\\Classes\\Directory\\shell',
                 'Software\\RegisteredApplications',
                 'Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts']:
        visit(path)
    return result


def installed_commands(values):
    """Validate present player registrations; never install a missing menu."""
    rows = []
    for path, entries in values.items():
        low = path.casefold()
        if not low.endswith('\\command'):
            continue
        classic = low.endswith('\\shell\\foxicmp\\command')
        qt = ('foxicmpq' in low) and ('\\shell\\open\\command' in low or low.endswith('\\shell\\foxicmpq\\command'))
        if not classic and not qt:
            continue
        command = next((v[1] for v in entries if v[0] == ''), '')
        expected = 'C:\\FoxBroxer\\Prg\\FoxicMPq\\FoxicMPq.exe' if qt else 'C:\\FoxBroxer\\Prg\\FoxicMP\\FoxicMP64.exe'
        valid = isinstance(command, str) and command.casefold().startswith(('"'+expected+'"').casefold()) and '"%1"' in command
        if qt:
            valid = valid and '--profile "C:\\FoxBroxer\\Prg\\FoxicMPq"'.casefold() in command.casefold()
        rows.append(dict(key=path, edition='windows-qt' if qt else 'windows-classic', valid=valid))
    assert rows and any(r['edition']=='windows-classic' for r in rows) and any(r['edition']=='windows-qt' for r in rows)
    assert all(r['valid'] for r in rows), [r for r in rows if not r['valid']]
    return rows

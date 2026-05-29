try:
    import yaml
except Exception:
    yaml = None
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEF_PATH = ROOT / 'shared' / 'definition.yaml'
PY_OUT = ROOT / 'ArUcoProject' / 'shared' / 'generated' / 'protocol_constants.py'
CS_OUT_DIR = ROOT / 'UnityProject' / 'Assets' / 'Scripts' / 'Generated'
CS_OUT = CS_OUT_DIR / 'ProtocolConstants.cs'

def load_def():
    try:
        with open(DEF_PATH, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception:
        # simple fallback parser for flat mappings and lists
        defs = {}
        cur = None
        with open(DEF_PATH, 'r', encoding='utf-8') as f:
            for raw in f:
                line = raw.rstrip('\n')
                if not line.strip() or line.strip().startswith('#'):
                    continue
                if not line.startswith(' '):
                    if ':' in line:
                        cur = line.split(':', 1)[0].strip()
                        defs[cur] = []
                    continue
                if cur is None:
                    continue
                stripped = line.strip()
                if stripped.startswith('- '):
                    defs[cur].append(stripped[2:].strip())
                    continue
                if ':' not in stripped:
                    continue
                if not isinstance(defs.get(cur), dict):
                    defs[cur] = {}
                k, v = stripped.split(':', 1)
                k = k.strip()
                v = v.strip()
                if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                    v = v[1:-1]
                defs[cur][k] = v
        return defs

def py_class_name(section):
    # 例: DATA_CHANNEL_TYPES → DataChannelType
    return ''.join(word.capitalize() for word in section.lower().split('_'))

def cs_class_name(section):
    # 例: DATA_CHANNEL_TYPES → DataChannelType
    return ''.join(word.capitalize() for word in section.lower().split('_'))

def generate_python(defn):
    lines = ['# Auto-generated from shared/definition.yaml', 'from enum import Enum', '']

    def py_enum_member_name(s: str) -> str:
        # Upper snake-case safe identifier
        name = ''.join(ch if ch.isalnum() else '_' for ch in str(s))
        name = name.strip('_')
        if not name or not name[0].isalpha():
            name = 'V_' + name
        return name.upper()

    for section, mapping in defn.items():
        # Lists -> class with string constants
        if isinstance(mapping, list):
            class_name = py_class_name(section)
            lines.append(f'class {class_name}:')
            for v in mapping:
                member = py_enum_member_name(v)
                lines.append(f'    {member} = {v!r}')
            lines.append('')
            continue

        # Dicts -> dict variable
        if isinstance(mapping, dict):
            lines.append(f'{section} = {{')
            for k, v in mapping.items():
                lines.append(f'    {k!r}: {v!r},')
            lines.append('}')
            lines.append('')
            continue

        # Fallback: emit repr
        lines.append(f'# Unsupported section type for {section!r}: {type(mapping).__name__}')
        lines.append('')

    return lines

def generate_csharp(defn):
    lines = [
        '// Auto-generated from shared/definition.yaml',
        'using System;',
        'using System.Collections.Generic;',
        '',
        'namespace Generated.ProtocolConstants',
        '{'
    ]

    def cs_const_name(k: str) -> str:
        name = ''.join(word.capitalize() for word in k.lower().split('_'))
        # ensure starts with letter
        if not name or not name[0].isalpha():
            # fallback: encode bytes as hex
            name = 'Key_' + ''.join(f'{ord(c):02X}' for c in k)
        # replace any non-alnum with underscore
        name = ''.join(ch if ch.isalnum() else '_' for ch in name)
        # UpperCamel (PascalCase)
        return name

    def cs_escape(s: str) -> str:
        return s.replace('\\', '\\\\').replace('"', '\\"')

    def cs_enum_member_name(s: str) -> str:
        raw = ''.join(ch if ch.isalnum() else '_' for ch in str(s))
        raw = raw.strip('_')
        if not raw or not raw[0].isalpha():
            raw = 'V_' + raw
        parts = [p.capitalize() for p in raw.split('_') if p]
        joined = ''.join(parts)
        # UpperCamel (PascalCase)
        return joined

    for section, mapping in defn.items():
        class_name = cs_class_name(section)

        # Lists -> C# static class with string constants
        if isinstance(mapping, list):
            lines.append(f'    public static class {class_name}')
            lines.append('    {')
            for v in mapping:
                cs_key = cs_const_name(str(v))
                lines.append(f'        public const string {cs_key} = "{cs_escape(str(v))}";')
            lines.append('    }')
            lines.append('')
            continue

        # Dicts -> static class with Dictionary To
        lines.append(f'    public static class {class_name}')
        lines.append('    {')
        lines.append('        public static readonly Dictionary<string, string> To;')
        lines.append('')
        lines.append('        static ' + class_name + '()')
        lines.append('        {')
        lines.append('            To = new Dictionary<string, string>()')
        lines.append('            {')
        if isinstance(mapping, dict):
            for k, v in mapping.items():
                lines.append(f'                {{ "{cs_escape(k)}", "{cs_escape(v)}" }},')
        else:
            for v in mapping:
                lines.append(f'                {{ "{cs_escape(v)}", "{cs_escape(v)}" }},')
        lines.append('            };')
        lines.append('        }')
        lines.append('    }')
        lines.append('')
    lines.append('}')
    return lines

def write_file(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('Wrote', path)

def main():
    defn = load_def()
    py_lines = generate_python(defn)
    cs_lines = generate_csharp(defn)
    write_file(PY_OUT, py_lines)
    write_file(CS_OUT, cs_lines)

if __name__ == '__main__':
    main()
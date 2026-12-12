import os
import sys


def check_bytes(data):
    def error(code):
        return 1, ['error ' + code]

    if len(data) > 4096:
        return error('too-long')
    if b'\0' in data:
        return error('bad-encoding')
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return error('bad-encoding')
    if line.startswith('\ufeff'):
        return error('bad-shape')
    if line.endswith('\n'):
        line = line[:-1]
        if line.endswith('\r'):
            line = line[:-1]
    if '\n' in line or '\r' in line:
        return error('bad-shape')

    tokens = []
    quoted = []
    i = 0
    bad_string = False
    bad_shape = False
    while i < len(line):
        if line[i] in ' \t':
            i += 1
            continue
        if line[i] == '"':
            i += 1
            value = ''
            closed = False
            while i < len(line):
                char = line[i]
                if char == '"':
                    i += 1
                    closed = True
                    break
                if char == '\\' and i + 1 < len(line) and line[i + 1] == '"':
                    value += '"'
                    i += 2
                elif char == '\\' and i + 1 < len(line):
                    value += line[i:i + 2]
                    i += 2
                else:
                    value += char
                    i += 1
            if not closed or (i < len(line) and line[i] not in ' \t'):
                bad_string = True
            tokens.append(value)
            quoted.append(True)
        else:
            start = i
            while i < len(line) and line[i] not in ' \t':
                if line[i] in '()':
                    bad_shape = True
                i += 1
            tokens.append(line[start:i])
            quoted.append(False)
    if tokens and not quoted[0] and tokens[0].lower() == 'naptr' and tokens[0].isascii():
        tokens.pop(0)
        quoted.pop(0)
    if bad_shape:
        return error('bad-shape')
    if bad_string:
        return error('bad-string')
    if len(tokens) != 6:
        return error('bad-shape')
    if quoted != [False, False, True, True, True, False]:
        return error('bad-string')

    def integer_valid(value):
        return 1 <= len(value) <= 5 and all('0' <= c <= '9' for c in value) and int(value) <= 65535

    if not integer_valid(tokens[0]):
        return error('bad-order')
    if not integer_valid(tokens[1]):
        return error('bad-preference')
    for index in (2, 3, 4):
        if len(tokens[index].encode('utf-8')) > 255:
            return error('bad-string')
        if index == 2 and any(not ('a' <= c <= 'z' or 'A' <= c <= 'Z' or '0' <= c <= '9') for c in tokens[index]):
            return error('bad-flags')
    replacement = tokens[5]
    if replacement != '.':
        if not replacement.endswith('.'):
            return error('bad-replacement')
        for label in replacement[:-1].split('.'):
            if not 1 <= len(label) <= 63:
                return error('bad-replacement')
            if not ('a' <= label[0] <= 'z' or 'A' <= label[0] <= 'Z'):
                return error('bad-replacement')
            if not ('a' <= label[-1] <= 'z' or 'A' <= label[-1] <= 'Z' or '0' <= label[-1] <= '9'):
                return error('bad-replacement')
            if any(not ('a' <= c <= 'z' or 'A' <= c <= 'Z' or '0' <= c <= '9' or c == '-') for c in label):
                return error('bad-replacement')
    if tokens[4] and replacement != '.':
        return error('both-set')
    return 0, []


def main():
    if len(sys.argv) != 2:
        print('usage', file=sys.stderr)
        return 2
    try:
        fd = os.open(sys.argv[1], os.O_RDONLY)
        try:
            data = b''
            while len(data) < 4097:
                chunk = os.read(fd, 4097 - len(data))
                if not chunk:
                    break
                data += chunk
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
    except (OSError, ValueError):
        print('unreadable', file=sys.stderr)
        return 2
    code, lines = check_bytes(data)
    for line in lines:
        print(line)
    return code


if __name__ == '__main__':
    sys.exit(main())

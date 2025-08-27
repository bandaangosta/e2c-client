"""
Parse utils
"""

import struct

def parse_float(_bytes):
    '''big-endian, 32-bit float'''
    return struct.unpack('>f', _bytes)[0]

def parse_int(_bytes):
    '''big-endian, signed 32-bit int'''
    return struct.unpack('>i', _bytes)[0]

def parse_uint(_bytes):
    '''big-endian, unsigned 32-bit int'''
    return struct.unpack('>I', _bytes)[0]


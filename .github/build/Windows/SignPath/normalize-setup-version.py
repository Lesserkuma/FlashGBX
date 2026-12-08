import ctypes
import struct
import sys
from ctypes import wintypes
from pathlib import Path

version = ctypes.WinDLL("version", use_last_error=True)
version.GetFileVersionInfoSizeW.argtypes = (wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD))
version.GetFileVersionInfoSizeW.restype = wintypes.DWORD
version.GetFileVersionInfoW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID)
version.GetFileVersionInfoW.restype = wintypes.BOOL

imagehlp = ctypes.WinDLL("imagehlp")
imagehlp.CheckSumMappedFile.argtypes = (wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD))
imagehlp.CheckSumMappedFile.restype = wintypes.LPVOID


def read_version_resource(path):
	filename = str(path)
	size = version.GetFileVersionInfoSizeW(filename, None)
	buffer = ctypes.create_string_buffer(size)
	if not size or not version.GetFileVersionInfoW(filename, 0, size, buffer):
		raise ctypes.WinError(ctypes.get_last_error())
	return bytearray(buffer.raw[:struct.unpack_from("<H", buffer)[0]])


def normalize_setup(binary, resource, expected_version):
	pe_offset = struct.unpack_from("<I", binary, 0x3C)[0]
	if binary[:2] != b"MZ" or binary[pe_offset:pe_offset + 4] != b"PE\0\0":
		raise ValueError("Setup is not a PE executable")
	optional_header = pe_offset + 24
	magic = struct.unpack_from("<H", binary, optional_header)[0]
	directories_offset = {0x10B: 96, 0x20B: 112}.get(magic)
	if directories_offset is None:
		raise ValueError("Setup has an unknown PE optional header")
	if any(struct.unpack_from("<II", binary, optional_header + directories_offset + 32)):
		raise ValueError("Expected an unsigned Setup executable")

	resource_offset = binary.find(resource)
	if resource_offset < 0 or binary.find(resource, resource_offset + 1) >= 0:
		raise ValueError("Setup version resource could not be located uniquely")

	for name, expected in (("ProductName", "FlashGBX"), ("ProductVersion", expected_version)):
		key = (name + "\0").encode("utf-16le")
		if resource.count(key) != 1:
			raise ValueError(f"Setup {name} resource entry could not be located uniquely")
		key_offset = resource.index(key)
		block_offset = key_offset - 6
		block_length, value_length, value_type = struct.unpack_from("<HHH", resource, block_offset)
		value_offset = (key_offset + len(key) + 3) & ~3
		value_end = value_offset + value_length * 2
		if block_offset % 4 or value_type != 1 or value_end > block_offset + block_length or value_end > len(resource):
			raise ValueError(f"Unexpected Setup {name} resource layout")
		value = resource[value_offset:value_end].decode("utf-16le")
		if not value.endswith("\0") or value[:-1].rstrip(" ") != expected:
			raise ValueError(f"Unexpected Setup {name}: {value!r} (expected {expected!r})")
		encoded = (expected + "\0").encode("utf-16le")
		resource[value_offset:value_end] = encoded.ljust(value_length * 2, b"\0")
		struct.pack_into("<H", resource, block_offset + 2, len(encoded) // 2)

	binary[resource_offset:resource_offset + len(resource)] = resource
	buffer = (ctypes.c_char * len(binary)).from_buffer(binary)
	old_checksum = wintypes.DWORD()
	checksum = wintypes.DWORD()
	if not imagehlp.CheckSumMappedFile(buffer, len(binary), ctypes.byref(old_checksum), ctypes.byref(checksum)):
		raise ValueError("Could not calculate the Setup PE checksum")
	struct.pack_into("<I", binary, optional_header + 64, checksum.value)


if __name__ == "__main__":
	path = Path(sys.argv[1]).resolve()
	binary = bytearray(path.read_bytes())
	normalize_setup(binary, read_version_resource(path), sys.argv[2])
	path.write_bytes(binary)

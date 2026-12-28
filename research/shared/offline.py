"""Prevent all network connections before importing the inference runtime. Linux only, fail closed."""
import ctypes as c
import errno, socket
lib=c.CDLL('libseccomp.so.2')
lib.seccomp_init.restype=c.c_void_p
ctx=c.c_void_p(lib.seccomp_init(0x7fff0000))
if not ctx:raise SystemExit('Offline isolation unavailable')
for call in 'socket socketpair connect sendto sendmsg sendmmsg'.split():
 num=lib.seccomp_syscall_resolve_name(call.encode())
 if num<0 or lib.seccomp_rule_add(ctx,0x50000|errno.EPERM,num,0)!=0:
  raise SystemExit('Could not block '+call)
if lib.seccomp_load(ctx)!=0:raise SystemExit('Cannot enforce network isolation')
lib.seccomp_release(ctx)
try:socket.socket()
except PermissionError: print('Socket creation blocked',flush=True)
else:raise SystemExit('Isolation failed')

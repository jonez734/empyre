"""The empyre install, one module per step. Each step is run through libempyre.runmodule with the install's connection.

Each step module provides init, access, buildargs and main(args, **kwargs) -> bool. main reads conn from kwargs and uses
only that session. A step returns False on failure and writes nothing partial. The step modules are registered before
runmodule runs them (see empyre.install.register).
"""

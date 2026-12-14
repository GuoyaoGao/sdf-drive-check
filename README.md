# sdf-drive-check

Find the velocity command topic and catch wheel joint typos in a Gazebo Sim
DiffDrive model before you start the simulator. The checker runs offline using
only the Python standard library.

## Quick start

Run these commands from the project directory with Python 3.10 or newer.
On Linux, use `python3` if needed.

```console
$ python sdf_drive_check.py examples/rover.sdf
[rover] /model/rover/cmd_vel
```

Try changing the value of `<left_joint>` in a copy of the example to
`left_axel`. The checker compares it with the joint declarations in the
same model and suggests a close match.

```text
[rover] /model/rover/cmd_vel
  - <left_joint> 'left_axel' not found in this model (did you mean 'left_axle'?)
```

For your own robot, replace the example path with a local model or world file.
The checker prints one line per inline `gz::sim::systems::DiffDrive` plugin.
It reports the configured topic, or the Gazebo Sim 8 default when omitted.
It also checks for missing, empty, unknown or reused wheel joint references
and nonpositive or nonfinite wheel dimensions. Multiple wheels per side are
supported.

| Exit code | Meaning |
| --- | --- |
| 0 | At least one matching plugin was found and the checks passed |
| 1 | A check failed or there was no matching inline plugin |
| 2 | The file could not be read, the XML was malformed, or the input was unsupported |

## 使用说明

小车不响应遥控时，可以先用这个工具检查 SDF 文件。如果输出为
`[rover] /model/rover/cmd_vel`，就核对遥控端的发布话题是否与它一致。
如果报告关节名拼写错误，请对照同一模型中 `<joint name="…">` 的声明检查。

示例只演示配置检查，未添加车轮碰撞体或外观。工具只读本地文件，不连接仿真器，
也不会发送运动指令。要确认正在运行的模型实际订阅了哪个话题，可在仿真启动后运行
`gz topic -i -t /model/rover/cmd_vel`，将话题替换为实际输出值。

## Scope and tests

The bundled example is a small configuration fixture without geometry.
The checker does not expand includes or macros, resolve scoped joint names,
validate the full SDF schema, or inspect live subscribers. A runtime model
rename may change the default topic. Use a resolved file with local joint
names for reliable results.

Run `python -m unittest -v` to execute the tests. For the underlying parameter
definitions, see the [Gazebo Sim 8 DiffDrive reference](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1DiffDrive.html).

## License

[MIT](LICENSE)

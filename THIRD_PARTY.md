# Third-party notices

## Rhubarb Lip Sync

The Windows distribution includes the Windows executable and speech resources from [Daniel Wolf's Rhubarb Lip Sync 1.14.0](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0). The [upstream license file](tools/LICENSE.md) contains the project license and third-party notices. Keep these notices with any copy of the bundled runtime. The source checkout omits the Windows executable and speech model.

The SHA-256 values below were measured locally on the release download and extracted executable.

| File | SHA-256 |
| --- | --- |
| Rhubarb-Lip-Sync-1.14.0-Windows.zip | `62fa416a8d5e382a3828ee4bef358ce520d0b4cabdeaea75a7ac266d098d1fe3` |
| tools/rhubarb.exe | `9e289c6b5939ef6b306a61e8105ec721fd8d52b3ce950d08891ea3cc7df5718d` |

## Demo and host software

The short English sample in examples/dialogue and the speaking preview use Microsoft Zira Desktop speech synthesis. The voice software is not included.

Blender, Unity, Unreal Engine, Python and FFmpeg are external tools. The engine folders contain integration source. No engine SDK, Unity project, Unreal installation or private project data is bundled.

The upstream license applies to the third-party components it identifies. This file grants no project-wide license.

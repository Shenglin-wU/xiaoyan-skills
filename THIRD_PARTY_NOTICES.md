# Third-Party Notices / 第三方授權聲明

本 repo 以 MIT 授權釋出（見 LICENSE）。下列技能含有或參考了第三方作品，各自的原授權聲明保留在對應檔案中。

| 技能 | 第三方作品 | 授權 | 用法 | 原授權聲明位置 |
|---|---|---|---|---|
| confetti-particles | canvas-confetti（Kiril Vatev），https://github.com/catdad/canvas-confetti | ISC | 粒子模型移植改寫成 Python | `skills/confetti-particles/confetti_particles/particles.py` 檔頭、該技能 README |
| gl-transitions-numpy | gl-transitions（各轉場原作者見該技能 README），https://github.com/gl-transitions/gl-transitions | MIT | 十種 GLSL 轉場改寫成 numpy / OpenCV | `skills/gl-transitions-numpy/gl_transitions_numpy/gl_transitions.py` 檔頭、該技能 README |
| video-sound-fx | Kenney *Interface Sounds 1.0*、*Impact Sounds*（www.kenney.nl） | CC0 1.0 | 原樣附上 15 個 .ogg 錄音 | `skills/video-sound-fx/video_sound_fx/sfx/Kenney-License.txt` |
| tw-lunar-calendar | lunar_python（6tail），https://github.com/6tail/lunar-python | MIT | 只用來一次產生農曆月首對照表（資料），未附上其程式碼 | 該技能 README |
| spoken-cleanup | Umless | Apache-2.0 | 只參考公開文章中的想法，未使用其程式碼 | 該技能 README |

執行時依賴的 PyPI 套件（numpy、Pillow、opencv-python、PyAV、OpenCC、python-docx、pypdf）各依其授權，由使用者自行安裝，不隨本 repo 散布。

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

# cdz200l

VMT-CDZ200L:  **C**onstruction Bull**D**o**Z**er, **L**ow Pressure Ground.  
A fictional 20-ton-class bulldozer model for the [AGX Dynamics](https://www.algoryx.se/agx-dynamics) physics engine.  
物理エンジンAGX Dynamicsに対応した架空20tクラスブルドーザモデル。

STEP形式のCADファイル、GLB(glTF)形式の3Dモデルファイルを含んでおり、AGX Dynamics以外の用途にも使用できます。

<img src="docs/cdz200l_bulldozing.gif" width="720">

## Repository structure

```shell
cdz200l
|-cdz200l_agxpy_standalone # AGX Pythonサンプルプログラム
|-agx_file                 # AGXファイル
|-spaceclaim_momentum      # SpaceClaim + Algoryx Momentumファイル
|-exchange_formats         # 汎用モデルファイル(glb、step)
|-docs                     # スペックシートなどのドキュメント
```

## Requirements

### [cdz200l_agxpy_standalone](#cdz200l_agxpy_standalone) 要件

- OS: Windows、Ubuntu
- AGX Dynamics >= 2.40.1.5
    - License modules: Core、Tracks、Terrain、Granular
    - 参考: [VMT Developer Portal(外部サイト)](https://developer.vmc-motion.com)
    - [お問合せ・トライアルライセンスの申し込み(外部サイト)](https://www.vmc-motion.com/%E3%81%8A%E5%95%8F%E3%81%84%E5%90%88%E3%82%8F%E3%81%9B/)
- Python: AGX Dynamicsが対応しているPythonバージョン
    - AGX最新版: [AGX Python Installation and requirements — AGX Dynamics documentation](https://www.algoryx.se/documentation/complete/agx/tags/latest/doc/UserManual/source/agx_python_scripting.html#agx-python-installation-and-requirements)
- オプション: XInput方式のゲームパッド

### spaceclaim_momentum 要件

- OS: Windows (Ubuntu非対応)
- Ansys SpaceClaim >= 2024 R2
- Algoryx Momentum >= 2.8.1

## Tested environments

- Windows 11、Python 3.10.12、AGX-2.41.2.0
- Ubuntu 22.04、ROS2 Humble、Python 3.10.12、AGX-2.41.1.0

## Download

リポジトリには複数の3Dモデルが含まれている。
フルクローンまたは必要なモデルのみをチェックアウトして使う。

- フルクローン: `git clone <REPO>`
- 部分チェックアウトの参考: [cet200/docs/git_sparse_checkout.md at main · vmc-motion/cet200](https://github.com/vmc-motion/cet200/blob/main/docs/git_sparse_checkout.md)

## cdz200l_agxpy_standalone

AGX DynamicsのPython APIを使用した、Python単体実行用のサンプルプログラムパッケージ。

### Pythonコマンドでサンプルプログラムを実行する

```shell
# Windows例
# AGXの環境変数が設定されたプロンプトを実行

# インストール
git clone <REPO>
cd cdz200l

# 【推奨】仮想環境の作成と有効化
python -m venv .venv
.venv\Scrpits\activate

# cdz200l_agxpy_standalone pythonパッケージのeditableインストール
cd cdz200l_agxpy_standalone
python -m pip install -r requirements.txt
python -m pip show cdz200l_agxpy_standalone

# プログラムの実行
cd src/cdz200l_agxpy_standalone/apps
python cdz200l_on_terrain.py
```

### ros2 runコマンドでサンプルプログラムを実行する

```shell
# AGXの環境変数が設定されたシェルで実行する

# インストール
mkdir -p ~/ros_ws/src
cd ~/ros_ws/src
git clone <REPO>

# 依存パッケージのインストール
cd ~/ros_ws
rosdep install --from-paths src --ignore-src -r -y

# ビルドとインストール
colcon build --symlink-install
source ~/ros2_ws/install/setup.bash
# インストール確認
ros2 pkg executables cdz200l_agxpy_standalone

# プログラムの実行
ros2 run cdz200l_agxpy_standalone cdz200l_on_terrain
```

### 操作方法

```shell
# ゲームパッド（XInput方式)
LB、RB: 前進
LT、RT: 後退
左スティック左右: ブレード左右チルト
右スティック左右: ブレード左右アングル
右スティック上下: ブレード上げ下げ

# キーボード
カーソルキー: 走行
a、s: ブレード左右チルト
j、k: ブレード上げ下げ
m、,: ブレード左右アングル
```

## その他

- [プログラムが参照するモデルファイル](docs/program_dependent_model_files.md)
- [3Dモデル変換パイプライン](docs/3d_modeling_pipeline.md)

## Contact

support@vmc-motion.com

## License

Copyright 2026 VMC Motion Technologies Co., Ltd.  
Licensed under the Apache-2.0 license.
See [LICENSE](LICENSE) and [Notice](NOTICE).

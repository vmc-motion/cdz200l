# 3Dモデル変換パイプライン(Windows)

1. 起点はCADソフトSpaceClaimのscdocファイル: `spaceclaim_momentum/cdz200l.scdoc`
1. SpaceClaimからエクスポート

    ```
    cdz200l.scdoc
    |-> agx_file/cdz200l.agx
    |-> exchange_formats/cdz200l.step, cdz200l.glb
    |-> exchange_formats/parts/各パーツのglb
    ```

[//]: # ([^1]: SpaceClaimが出力するglbファイルは黒線が入ってしまうので、Blenderを使いglbを再変換して、daeファイルに出力している。Blender4.2を使用。)

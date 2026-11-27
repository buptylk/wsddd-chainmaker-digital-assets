# 长安链数字资产管理

长安链开源训练营基础大作业，队伍标识为 wsddd。项目通过 Flask 页面调用 ChainMaker CMC，演示 CMNFA 数字资产的分类、铸造、查询、授权、转移和销毁。页面展示实际链上结果及对应的交易编号。原实验在 ChainMaker 2.3.4 与 Go 合约引擎 2.3.6 环境中运行。

- app.py 与 templates/index.html 提供界面及 CMC 调用。
- contract/ 保存上游合约源码、Go 依赖清单、测试和许可证。
- build_contract.sh 构建部署所需的 7z 合约包。
- runtime.example.json 给出配置格式，requirements.txt 列出 Python 直接依赖，requirements.lock.txt 记录实验使用的版本。

## 构建和部署

准备一条启用了 Go 合约运行时的 ChainMaker 实验链、对应版本的 CMC、Linux 构建环境、Go 和 7-Zip。仓库中的合约包可以通过源码重新构建：

    bash build_contract.sh

产物位于 contract/wsddd_cmnfa.7z。以下命令从项目根目录执行。将占位路径替换成实验链的真实路径。多组织背书时，按相同顺序填写逗号分隔的签名私钥和证书路径：

    CMC=/path/to/chainmaker/bin/cmc
    OWNER_SDK=/path/to/local/sdk-owner.yml
    ADMIN_KEYS=/path/to/admin.sign.key
    ADMIN_CERTS=/path/to/admin.sign.crt

    "$CMC" client contract user create \
      --contract-name=wsddd_cmnfa \
      --runtime-type=DOCKER_GO \
      --byte-code-path=contract/wsddd_cmnfa.7z \
      --version=1.0 --params='{}' --sync-result=true \
      --admin-key-file-paths="$ADMIN_KEYS" \
      --admin-crt-file-paths="$ADMIN_CERTS" \
      --sdk-conf-path="$OWNER_SDK" --enable-cert-hash=false

合约的默认管理员为部署交易的发起者。上例用 owner 的 SDK 发起部署，以便 owner 设置分类并铸造资产。若同名合约已部署，可直接使用已有合约。

## 配置和运行

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    cp runtime.example.json runtime.json

编辑 runtime.json，填写本机 CMC 路径、两个测试身份的 SDK 配置路径和各自签名证书派生的链上地址。按原实验设置使用 Ethereum 地址类型，填写小写的 40 位十六进制地址，省略 0x 前缀。然后运行：

    python app.py

在浏览器打开 http://127.0.0.1:18080。页面以所选实验身份签名，因此应仅在受控实验环境中运行。将真实 SDK 配置、私钥和生成的 evidence/ 日志保存在本地。

## 演示流程

1. 选 owner，设置分类并用新资产编号铸造给 owner。
2. 查询所有者、URI 和元数据。TokenURI 返回分类 URI 与资产编号拼接的结果，TokenMetadata 返回铸造时的元数据。
3. 用 owner 授权 recipient，再切换为 recipient 执行转移。用 OwnerOf 和 BalanceOf 复核。
4. 用当前所有者执行 Burn。销毁后 OwnerOf 返回零地址，账户余额扣减。这个版本的 TotalSupply 统计累计发行量，销毁后该计数不递减。

## 上游源码

合约来自 [ChainMaker contracts-go 的 standard-nfa](https://git.chainmaker.org.cn/contracts/contracts-go/-/tree/master/standard-nfa)。验收使用的上游改动记录为 24691facca50195ef3938116f92408c7fe83fb4e，合约文件保留原版权声明和 Apache-2.0 许可证。应用页面和 CMC 适配使用了 AI 辅助。

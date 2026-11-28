# Metadata Tools
- javarchive.synthetic：离线生成虚构测试记录，config 为 count（1–50）及 prefix，payload 为 {}。
- javarchive.json-importer：config 为 {}，payload 为 {"works":[{"namespace":"test","identifier":"001","title":"Synthetic record"}]}。
- javarchive.normalizer：config title_form 为 NFC 或 NFKC，payload 同上；规范化标题空白和 Unicode。
默认停用。不连接网络，不处理真实网站账号或下载文件。预览后明确导入，重复编号跳过。

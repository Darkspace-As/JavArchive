# RC.8 预构建私有镜像

默认仍从源码构建。可选私有 GitHub Actions 工作流 Private candidate images，手动 Run workflow，要求仓库为 private 且目标精确 commit 的 CI 成功；不需要 packages:write 权限，不自动发布到 GHCR 或其他注册表。生成 linux/amd64 两个镜像的 gzip Docker archive、COMMIT、images.env、SHA256SUMS，私有 Actions 产物保留7天。仓库访问权限控制产物访问，不应改为公开仓库；下载后由管理员安全保管。校验和用于完整性校验，不是签名。当前不提供 ARM64、自动更新或签名证明。

下载归档后在可信宿主机核对 COMMIT 与审核过的提交，使用对应源码的 Compose 文件。进入解压出的产物目录：

```sh
sha256sum -c SHA256SUMS
docker load -i javarchive-images.tar.gz
```

从 images.env 读取两个可信镜像标签，将它们作为环境变量（手工核对后 export），在仓库根执行：

```sh
docker compose -f compose.yaml -f compose.images.yaml config --quiet
docker compose -f compose.yaml -f compose.images.yaml up --no-build -d --wait
```

可再追加 -f compose.private-https.yaml 使用已预检的私有 TLS 配置。升级前按 backup.md 和 upgrade.md 备份与独立演练；不要自动覆盖库，不要使用 down -v。预构建镜像没有自定义第三方插件，定制插件需要审核后的自建镜像并保持全部后端角色版本一致。

GHCR 是可选后续分发途径：先由管理员确认组织策略、创建并检查两个目标包的可见性为 Private、授权访问者，明确批准后才进行镜像标记/发布，使用只读权限登录拉取，优先用经过验证的 digest。仓库私有不等于包一定私有。当前工作流不含自动推送，实际 GHCR 包及权限未配置或验证。

# AI-one-click-generator-for-Xiaohongshu-posts-with-images-and-texts
# AI一键发布小红薯文章，自动生成图片和文案,限个人学习使用，禁止商业用途！

简述:
这是一个可以根据用户提示词，自动生成图片和文章内容，一键发布图文到小红薯平台的AGENT。
效果如图:

<img width="1320" height="1530" alt="微信图片_20260731130605_193_5" src="https://github.com/user-attachments/assets/e31c30a0-6d74-4810-b8bb-484ea4146ef9" />

<img width="1200" height="2257" alt="微信图片_20260731131037_194_5" src="https://github.com/user-attachments/assets/30fdeb4f-ddca-4ef3-9e83-8b2185e2089b" />

底层BACKEND代码，借鉴参考xpzouying xiaohongshu-mcp，详情可以去他的storeware看看


AGENT启动步骤:
1.win+R CMD窗口输入以下命令:

-login目录,main.go是登录文件,首次使用都要登录，登录成功后就能长期使用了
go run main.go

-总目录: go run . 把所有BACKEND依赖启动

-client目录，启动RedNoteServerMCP，Request，**Request代码第10行要配置你自己的大模型key：

py RedNoteServerMCP.py
py Request.py


2.所有代码都运行后，当你看到CMD窗口显示这个说明已经小红薯AGENT已经启动了，接下来你就可以在页面autoCreateRedNote.html一键发布你想要的文章啦
<img width="1890" height="904" alt="7921a682-2c97-402d-aada-9d182a4bfaf2" src="https://github.com/user-attachments/assets/0dd727b0-7808-4b06-9597-1e3ec99aacc2" />

3.后续有空会增加更多的功能，你也可以在RedNoteServerMCP.py121行DIY自己想要的功能



#!/bin/bash

echo "======================================"
echo "emEdit 前端显示问题修复验证"
echo "======================================"
echo ""

echo "1. 检查CSS构建结果"
echo "--------------------------------------"
CSS_FILE=$(ls dist/assets/*.css 2>/dev/null | head -1)
if [ -f "$CSS_FILE" ]; then
  echo "✓ CSS文件存在: $CSS_FILE"

  if grep -q ".btn-save" "$CSS_FILE"; then
    echo "✓ .btn-save 样式已包含"
  else
    echo "✗ .btn-save 样式缺失"
  fi

  if grep -q ".template-select" "$CSS_FILE"; then
    echo "✓ .template-select 样式已包含"
  else
    echo "✗ .template-select 样式缺失"
  fi

  if grep -q ".emr-main" "$CSS_FILE"; then
    echo "✓ .emr-main 样式已包含"
  else
    echo "✗ .emr-main 样式缺失"
  fi
else
  echo "✗ CSS文件不存在，需要运行 npm run build"
fi
echo ""

echo "2. 检查源代码修复"
echo "--------------------------------------"

# 检查App.css
if grep -q "^.emr-main {" src/App.css; then
  echo "✓ App.css 中 .emr-main 选择器已修复"
else
  echo "✗ App.css 中 .emr-main 选择器仍有问题"
fi

# 检查Toolbar.tsx
if grep -q "c: any" src/emEdit/components/Toolbar.tsx; then
  echo "✓ Toolbar.tsx TypeScript 类型错误已修复"
else
  echo "✗ Toolbar.tsx TypeScript 类型错误仍存在"
fi

echo ""
echo "3. 检查后端API"
echo "--------------------------------------"
API_RESPONSE=$(curl -s http://localhost:8000/api/templates 2>/dev/null)
if echo "$API_RESPONSE" | grep -q "templates"; then
  TEMPLATE_COUNT=$(echo "$API_RESPONSE" | grep -o '"id":' | wc -l | tr -d ' ')
  echo "✓ 后端API正常，返回 $TEMPLATE_COUNT 种病历类型"
else
  echo "✗ 后端API异常或未启动"
fi

echo ""
echo "4. 检查前端服务"
echo "--------------------------------------"
if curl -s http://localhost:5175 >/dev/null 2>&1; then
  echo "✓ 前端服务运行正常 (http://localhost:5175)"
else
  echo "✗ 前端服务未启动"
fi

echo ""
echo "======================================"
echo "修复总结"
echo "======================================"
echo ""
echo "问题1: 保存按钮无文字"
echo "  根源: App.css 第168-169行缺少 .emr-main 选择器头部，"
echo "        导致CSS解析错误，整个样式表失效"
echo "  修复: 补全 .emr-main { 选择器并添加 .emedit-loading 样式"
echo ""
echo "问题2: 病历类型选择框无选项"
echo "  根源: 同样由于CSS解析错误导致页面渲染异常"
echo "  修复: 修复CSS后自动解决"
echo ""
echo "附加修复: Toolbar.tsx TypeScript类型错误"
echo "  将 c: { text?: string } 改为 c: any 以匹配Tiptap类型"
echo ""

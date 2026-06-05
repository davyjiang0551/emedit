import { chromium } from 'playwright';

async function testUI() {
  const browser = await chromium.launch();
  const page = await browser.newPage();

  console.log('访问前端页面...');
  await page.goto('http://localhost:5175');

  // 等待页面加载
  await page.waitForTimeout(2000);

  // 测试1：保存按钮文字
  console.log('\n测试1：检查保存按钮文字');
  const saveButton = await page.locator('.btn-save').first();
  const saveButtonText = await saveButton.textContent();
  console.log(`  - 按钮文本: "${saveButtonText}"`);

  if (saveButtonText.includes('保存')) {
    console.log('  ✓ 保存按钮文字正常显示');
  } else {
    console.log('  ✗ 保存按钮文字未显示');
  }

  // 测试2：病历类型选择框
  console.log('\n测试2：检查病历类型选择框');
  const select = await page.locator('.template-select').first();
  const options = await select.locator('option').allTextContents();
  console.log(`  - 选项数量: ${options.length}`);
  console.log(`  - 选项内容: ${options.join(', ')}`);

  if (options.length > 0) {
    console.log('  ✓ 病历类型选择框正常显示');
  } else {
    console.log('  ✗ 病历类型选择框未显示选项');
  }

  // 测试3：API调用
  console.log('\n测试3：检查API调用');
  const apiResponse = await page.evaluate(async () => {
    const res = await fetch('http://localhost:8000/api/templates');
    return await res.json();
  });
  console.log(`  - API返回病历类型数量: ${apiResponse.templates.length}`);

  // 截图
  await page.screenshot({ path: 'test-result.png' });
  console.log('\n已保存截图: test-result.png');

  await browser.close();
  console.log('\n测试完成');
}

testUI().catch(console.error);

extends GdUnitTestSuite
## I centesimi del Run scritti come euro.


func test_round_euros_have_no_decimals() -> void:
	assert_str(MoneyText.text(0)).is_equal("0 €")
	assert_str(MoneyText.text(400)).is_equal("4 €")


func test_cents_use_the_comma() -> void:
	assert_str(MoneyText.text(360)).is_equal("3,60 €")
	assert_str(MoneyText.text(5)).is_equal("0,05 €")


func test_a_change_has_its_sign() -> void:
	assert_str(MoneyText.delta(35000)).is_equal("+350 €")
	assert_str(MoneyText.delta(-240000)).is_equal("−2.400 €")


func test_thousands_are_grouped() -> void:
	assert_str(MoneyText.text(100000)).is_equal("1.000 €")
	assert_str(MoneyText.text(1000000000)).is_equal("10.000.000 €")
	assert_str(MoneyText.text(-150)).is_equal("-1,50 €")

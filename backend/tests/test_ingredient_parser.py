import pytest
from app.services.ingredient_parser import IngredientParser

def test_ingredient_parser_basic_comma_separated():
    """Test basic comma-separated ingredient parsing"""
    parser = IngredientParser()
    result = parser.parse("flour, sugar, salt, water")
    assert result == ["flour", "sugar", "salt", "water"]

def test_ingredient_parser_semicolon_separated():
    """Test semicolon-separated ingredient parsing"""
    parser = IngredientParser()
    result = parser.parse("flour; sugar; salt; water")
    assert result == ["flour", "sugar", "salt", "water"]

def test_ingredient_parser_line_break_separated():
    """Test line break separated ingredient parsing"""
    parser = IngredientParser()
    result = parser.parse("flour\nsugar\nwater\nsalt")
    assert result == ["flour", "sugar", "water", "salt"]

def test_ingredient_parser_mixed_delimiters():
    """Test mixed delimiter handling"""
    parser = IngredientParser()
    result = parser.parse("flour; sugar\nwater, salt")
    assert result == ["flour", "sugar", "water", "salt"]

def test_ingredient_parser_with_prefixes():
    """Test handling of common prefixes"""
    parser = IngredientParser()
    
    result1 = parser.parse("Ingredients: flour, sugar, salt")
    assert result1 == ["flour", "sugar", "salt"]
    
    result2 = parser.parse("Contains: wheat flour, cane sugar")
    assert result2 == ["wheat flour", "cane sugar"]

def test_ingredient_parser_with_parentheses():
    """Test handling of parentheses with descriptive content"""
    parser = IngredientParser()
    
    result1 = parser.parse("flour, sugar (brown), salt")
    assert result1 == ["flour", "sugar (brown)", "salt"]
    
    result2 = parser.parse("wheat flour, sugar (organic), sea salt")
    assert result2 == ["wheat flour", "sugar (organic)", "sea salt"]

def test_ingredient_parser_with_percentages():
    """Test removal of percentage indicators"""
    parser = IngredientParser()
    
    result1 = parser.parse("flour, sugar (10%), salt")
    assert result1 == ["flour", "sugar", "salt"]
    
    result2 = parser.parse("water, sugar 15%, salt")
    assert result2 == ["water", "sugar", "salt"]

def test_ingredient_parser_with_and_delimiter():
    """Test handling of 'and' as delimiter"""
    parser = IngredientParser()
    result = parser.parse("flour and sugar and salt")
    assert result == ["flour", "sugar", "salt"]

def test_ingredient_parser_multiple_spaces():
    """Test handling of multiple spaces as delimiters"""
    parser = IngredientParser()
    result = parser.parse("flour  sugar  salt  water")
    assert result == ["flour", "sugar", "salt", "water"]

def test_ingredient_parser_empty_input():
    """Test handling of empty or whitespace-only input"""
    parser = IngredientParser()
    
    assert parser.parse("") == []
    assert parser.parse("   ") == []
    assert parser.parse(None) == []

def test_ingredient_parser_whitespace_handling():
    """Test proper whitespace trimming"""
    parser = IngredientParser()
    result = parser.parse("  flour  ,  sugar  ,  salt  ")
    assert result == ["flour", "sugar", "salt"]

def test_ingredient_parser_ignore_short_artifacts():
    """Test ignoring single characters and parsing artifacts"""
    parser = IngredientParser()
    result = parser.parse("flour, a, sugar, , salt")
    assert result == ["flour", "sugar", "salt"]

def test_ingredient_parser_complex_formatting():
    """Test complex real-world formatting scenarios"""
    parser = IngredientParser()
    
    # Complex ingredient list with multiple formatting issues
    complex_text = """
    Ingredients: wheat flour, sugar (brown) 15%, 
    sea salt; water and 
    vanilla extract (natural), 
    baking powder
    """
    
    result = parser.parse(complex_text)
    expected = ["wheat flour", "sugar (brown)", "sea salt", "water", "vanilla extract (natural)", "baking powder"]
    assert result == expected

def test_ingredient_parser_case_normalization():
    """Test that ingredients are normalized to lowercase"""
    parser = IngredientParser()
    result = parser.parse("FLOUR, Sugar, SALT")
    assert result == ["flour", "sugar", "salt"]

def test_ingredient_parser_punctuation_cleanup():
    """Test removal of trailing punctuation"""
    parser = IngredientParser()
    result = parser.parse("flour., sugar:, salt;")
    assert result == ["flour", "sugar", "salt"]
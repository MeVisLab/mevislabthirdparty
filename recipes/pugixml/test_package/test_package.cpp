#include <pugixml.hpp>

#include <cstring>
#include <iostream>

int main()
{
    pugi::xml_document document;
    const pugi::xml_parse_result result = document.load_string(
        "<scene><mesh name=\"cube\" vertices=\"8\"/><mesh name=\"cone\" vertices=\"33\"/></scene>");
    if (!result)
    {
        std::cerr << "parsing failed: " << result.description() << std::endl;
        return 1;
    }

    const pugi::xpath_node mesh = document.select_node("/scene/mesh[@vertices > 10]");
    if (!mesh || std::strcmp(mesh.node().attribute("name").value(), "cone") != 0)
    {
        std::cerr << "XPath query returned the wrong node" << std::endl;
        return 1;
    }

    std::cout << "pugixml " << PUGIXML_VERSION << ": found mesh '"
              << mesh.node().attribute("name").value() << "'" << std::endl;
    return 0;
}
